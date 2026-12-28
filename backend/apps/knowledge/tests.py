import io
import json
from unittest.mock import patch

import httpx
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.accounts.profiles import TEACHER_GROUP
from apps.materials.models import Material, Subject
from apps.materials.services import review_material, set_material_active
from apps.speech.models import Transcription

from .chunking import is_title, split_into_chunks
from .embeddings import embed_texts
from .extraction import ExtractionError, extract_text
from .management.commands.index_fictitious_materials import (
    CONTENT_DIR,
    MATERIALS,
)
from .models import IngestionJob
from .tasks import ingest_material, remove_material_from_index
from .vector_store import (
    delete_material_chunks,
    get_client,
    replace_material_chunks,
    search_chunks,
)

# Nos testes os arquivos ficam em memória, sem gravar no RustFS
IN_MEMORY_STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {
        'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage',
    },
}
TEST_COLLECTION = 'tutor_chunks_test'


def make_pptx(title, body):
    """Gera um PPTX de um slide, para testar a extração de verdade."""
    from pptx import Presentation
    from pptx.util import Inches

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    slide.shapes.title.text = title
    box = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(8), Inches(2))
    box.text_frame.text = body
    buffer = io.BytesIO()
    presentation.save(buffer)
    return buffer.getvalue()


class MaterialTestMixin:
    """Cria matéria, professor, revisor e um material de slides."""

    def create_material(self, kind=Material.Kind.SLIDES, content=None):
        teacher = User.objects.create(
            username=f'prof{Material.objects.count()}'
        )
        teacher.groups.add(Group.objects.get(name=TEACHER_GROUP))
        subject, _ = Subject.objects.get_or_create(
            code='FIS101', defaults={'name': 'Física I'}
        )
        content = content or make_pptx('Leis de Newton', 'Inércia.')
        return Material.objects.create(
            subject=subject,
            teacher=teacher,
            title='Aula 1',
            kind=kind,
            file=SimpleUploadedFile('aula.pptx', content),
        )


class ChunkingTests(SimpleTestCase):
    def test_empty_text_has_no_chunks(self):
        self.assertEqual(split_into_chunks('   '), [])

    def test_short_text_is_one_chunk(self):
        self.assertEqual(split_into_chunks('Um parágrafo.'), ['Um parágrafo.'])

    def test_chunks_respect_size_and_overlap(self):
        paragraphs = [f'Parágrafo {n} ' + 'palavra ' * 30 for n in range(20)]
        chunks = split_into_chunks(
            '\n\n'.join(paragraphs), size=500, overlap=80
        )
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 500 for chunk in chunks))
        # O começo de cada trecho repete o fim do anterior
        for previous, current in zip(chunks, chunks[1:]):
            self.assertIn(current.split('\n\n')[0], previous)

    def test_long_paragraph_is_split_between_words(self):
        chunks = split_into_chunks('palavra ' * 200, size=300, overlap=0)
        self.assertTrue(all(len(chunk) <= 300 for chunk in chunks))
        self.assertTrue(all(not chunk.endswith('palav') for chunk in chunks))

    def test_overlap_must_be_smaller_than_size(self):
        with self.assertRaises(ValueError):
            split_into_chunks('texto', size=100, overlap=100)

    def test_each_heading_starts_a_chunk(self):
        text = (
            '# Aula 1\n\n## Média\n\nÉ a soma dividida pela quantidade.\n\n'
            '## Mediana\nÉ o valor do meio.'
        )
        self.assertEqual(
            split_into_chunks(text),
            [
                # Títulos seguidos ficam juntos
                '# Aula 1\n\n## Média\n\nÉ a soma dividida pela quantidade.',
                '## Mediana\nÉ o valor do meio.',
            ],
        )

    def test_each_slide_is_a_chunk_with_its_notes(self):
        text = (
            '<!-- Slide number: 1 -->\n# Inércia\nO corpo mantém o estado.'
            '\n\n### Notes:\nCitar o ônibus.\n\n'
            '<!-- Slide number: 2 -->\n# Segunda lei\nF = m · a'
        )
        self.assertEqual(
            split_into_chunks(text),
            [
                '# Inércia\nO corpo mantém o estado.'
                '\n\n### Notes:\nCitar o ônibus.',
                '# Segunda lei\nF = m · a',
            ],
        )

    def test_pdf_titles_without_markup_start_a_chunk(self):
        # A quebra de página (\\f) vem colada no título da página seguinte
        text = (
            'População e amostra\n\nPopulação é o conjunto de todos os\n'
            'elementos.\n\n\fMedidas de dispersão\n\nAmplitude é a diferença.'
        )
        self.assertEqual(
            split_into_chunks(text),
            [
                'População e amostra\n\nPopulação é o conjunto de todos os\n'
                'elementos.',
                'Medidas de dispersão\n\nAmplitude é a diferença.',
            ],
        )

    def test_what_counts_as_a_title(self):
        titles = [
            '## Consentimento',
            '## Consentimento\nTexto logo abaixo.',
            'Medidas de dispersão',
            'Índice',
            '2.1 Variáveis aleatórias',
            '1 INTRODUÇÃO',
            '**Bases legais**',
        ]
        not_titles = [
            'Moda é o valor que mais se repete.',
            'Exemplos:',
            'variável discreta',
            '- Item da lista',
            '    Idade = 20',
            'Uma linha\nOutra linha',
            '12',
            '**',
            'Palavra ' * 20,
        ]
        for block in titles:
            with self.subTest(title=block):
                self.assertTrue(is_title(block))
        for block in not_titles:
            with self.subTest(not_title=block):
                self.assertFalse(is_title(block))

    def test_code_comment_is_not_a_title(self):
        code = '```\na = 1\n\n# soma os valores\n\nb = a + 1\n```'
        text = f'## Exemplo\n\nVeja o código:\n\n{code}'
        self.assertEqual(split_into_chunks(text), [text])

    def test_long_section_repeats_its_title(self):
        items = '\n\n'.join(f'{n}. ' + 'palavra ' * 20 for n in range(9))
        chunks = split_into_chunks(
            f'## Bases legais\n\n{items}', size=500, overlap=50
        )
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertTrue(chunk.startswith('## Bases legais\n\n'))
            self.assertLessEqual(len(chunk), 500)
            self.assertIn('palavra', chunk)


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class ExtractionTests(MaterialTestMixin, TestCase):
    def test_slides_are_read_by_markitdown(self):
        material = self.create_material(
            content=make_pptx('Leis de Newton', 'Todo corpo tende à inércia.')
        )
        text = extract_text(material)
        self.assertIn('Leis de Newton', text)
        self.assertIn('Todo corpo tende à inércia.', text)

    def test_recording_waits_for_transcription(self):
        material = self.create_material(kind=Material.Kind.LECTURE_RECORDING)
        with self.assertRaises(ExtractionError):
            extract_text(material)

    def test_recording_uses_finished_transcription(self):
        material = self.create_material(kind=Material.Kind.LECTURE_RECORDING)
        Transcription.objects.create(
            material=material,
            status=Transcription.Status.DONE,
            text='Hoje vamos falar de inércia.',
        )
        self.assertEqual(
            extract_text(material), 'Hoje vamos falar de inércia.'
        )


@override_settings(EMBEDDING_BATCH_SIZE=2, EMBEDDING_API_KEY='chave-teste')
class EmbeddingsTests(SimpleTestCase):
    def test_vectors_keep_text_order_across_batches(self):
        """A API pode responder fora de ordem; o vetor volta ao seu texto."""
        requests = []

        def handler(request):
            requests.append(request)
            texts = json.loads(request.content)['input']
            data = [
                {'index': i, 'embedding': [float(len(t))]}
                for i, t in enumerate(texts)
            ]
            return httpx.Response(200, json={'data': list(reversed(data))})

        real_client = httpx.Client

        def client_with_fake_api(**kwargs):
            return real_client(
                transport=httpx.MockTransport(handler), **kwargs
            )

        with patch(
            'apps.knowledge.embeddings.httpx.Client',
            side_effect=client_with_fake_api,
        ):
            vectors = embed_texts(['a', 'bb', 'ccc'])

        self.assertEqual(vectors, [[1.0], [2.0], [3.0]])
        self.assertEqual(len(requests), 2)
        self.assertEqual(
            requests[0].headers['Authorization'], 'Bearer chave-teste'
        )


@override_settings(
    STORAGES=IN_MEMORY_STORAGES, QDRANT_COLLECTION=TEST_COLLECTION
)
class VectorStoreTests(MaterialTestMixin, TestCase):
    """Usa o Qdrant de verdade, numa coleção só de testes."""

    @classmethod
    def tearDownClass(cls):
        get_client().delete_collection(TEST_COLLECTION)
        super().tearDownClass()

    def setUp(self):
        get_client().delete_collection(TEST_COLLECTION)

    def create_approved_material(self):
        """A busca só usa material aprovado e ativo."""
        material = self.create_material()
        reviewer, _ = User.objects.get_or_create(username='administrador')
        Material.objects.filter(pk=material.pk).update(
            status=Material.Status.APPROVED,
            reviewed_by=reviewer,
            reviewed_at=timezone.now(),
        )
        material.refresh_from_db()
        return material

    def test_search_stays_inside_the_subject(self):
        physics = self.create_approved_material()
        chemistry = self.create_approved_material()
        chemistry.subject = Subject.objects.create(
            code='QUI101', name='Química'
        )
        chemistry.save()
        replace_material_chunks(physics, ['inércia'], [[1.0, 0.0, 0.0]])
        replace_material_chunks(chemistry, ['átomos'], [[1.0, 0.0, 0.0]])

        results = search_chunks(physics.subject_id, [1.0, 0.0, 0.0])

        self.assertEqual([r['text'] for r in results], ['inércia'])
        self.assertEqual(results[0]['material_id'], physics.pk)

    def test_replacing_does_not_duplicate_and_delete_removes(self):
        material = self.create_approved_material()
        vectors = [[1.0, 0.0], [0.0, 1.0]]
        replace_material_chunks(material, ['um', 'dois'], vectors)
        replace_material_chunks(material, ['um', 'dois'], vectors)
        self.assertEqual(
            len(search_chunks(material.subject_id, [1.0, 0.0])), 2
        )

        delete_material_chunks(material.pk)
        self.assertEqual(search_chunks(material.subject_id, [1.0, 0.0]), [])

    def test_search_without_collection_finds_nothing(self):
        material = self.create_approved_material()
        self.assertEqual(search_chunks(material.subject_id, [1.0, 0.0]), [])

    def test_search_ignores_leftovers_of_unusable_materials(self):
        """Sobras no índice de material recusado, desativado ou apagado."""
        usable = self.create_approved_material()
        leftovers = [self.create_approved_material() for _ in range(3)]
        for material in [usable, *leftovers]:
            replace_material_chunks(
                material, [f'trecho {material.pk}'], [[1.0, 0.0]]
            )
        rejected, disabled, deleted = leftovers
        Material.objects.filter(pk=rejected.pk).update(
            status=Material.Status.REJECTED, rejection_reason='Erro.'
        )
        Material.objects.filter(pk=disabled.pk).update(active=False)
        deleted.delete()

        results = search_chunks(usable.subject_id, [1.0, 0.0])

        self.assertEqual([r['material_id'] for r in results], [usable.pk])

    def test_subject_without_usable_material_finds_nothing(self):
        material = self.create_material()
        replace_material_chunks(material, ['pendente'], [[1.0, 0.0]])
        self.assertEqual(search_chunks(material.subject_id, [1.0, 0.0]), [])

    def test_changing_vector_size_is_refused(self):
        material = self.create_material()
        replace_material_chunks(material, ['um'], [[1.0, 0.0]])
        with self.assertRaises(ValueError):
            replace_material_chunks(material, ['um'], [[1.0, 0.0, 0.0]])


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class IngestionFlowTests(MaterialTestMixin, TestCase):
    """Fluxo da aprovação até o índice, com embeddings e Qdrant simulados."""

    def setUp(self):
        self.reviewer = User.objects.create(username='administrador')
        self.material = self.create_material(
            content=make_pptx('Leis de Newton', 'Todo corpo tende à inércia.')
        )

    def approve(self):
        with (
            patch.object(ingest_material, 'delay') as delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            review_material(
                self.material, self.reviewer, Material.Status.APPROVED
            )
        return delay

    def test_approval_sends_material_to_the_queue(self):
        delay = self.approve()
        job = IngestionJob.objects.get(material=self.material)
        delay.assert_called_once_with(job.pk)

    @patch('apps.knowledge.tasks.replace_material_chunks')
    @patch(
        'apps.knowledge.tasks.embed_texts',
        side_effect=lambda chunks: [[0.1, 0.2]] * len(chunks),
    )
    def test_task_indexes_the_material(self, embed, replace):
        self.approve()
        job = IngestionJob.objects.get(material=self.material)
        ingest_material(job.pk)

        job.refresh_from_db()
        self.assertEqual(job.status, IngestionJob.Status.INDEXED)
        self.assertEqual(job.chunk_count, 1)
        self.assertIsNotNone(job.finished_at)
        chunks = replace.call_args.args[1]
        self.assertIn('Todo corpo tende à inércia.', chunks[0])
        # O título do material entra no vetor, mas não no trecho gravado
        [embedded] = embed.call_args.args[0]
        self.assertEqual(embedded, f'{self.material.title}\n{chunks[0]}')

    @patch(
        'apps.knowledge.tasks.embed_texts',
        side_effect=httpx.HTTPStatusError(
            'erro', request=None, response=httpx.Response(500)
        ),
    )
    def test_failure_is_recorded_on_the_job(self, embed):
        self.approve()
        job = IngestionJob.objects.get(material=self.material)
        with self.assertRaises(httpx.HTTPStatusError):
            ingest_material(job.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, IngestionJob.Status.FAILED)
        self.assertEqual(job.error, 'erro')

    @patch('apps.knowledge.tasks.extract_text')
    def test_rejected_material_is_not_indexed(self, extract):
        self.approve()
        job = IngestionJob.objects.get(material=self.material)
        Material.objects.filter(pk=self.material.pk).update(
            status=Material.Status.REJECTED, rejection_reason='Erro.'
        )
        ingest_material(job.pk)
        extract.assert_not_called()

    @patch('apps.knowledge.tasks.delete_material_chunks')
    def test_rejection_after_approval_removes_from_index(self, delete):
        self.approve()
        with (
            patch.object(remove_material_from_index, 'delay') as delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            review_material(
                self.material,
                self.reviewer,
                Material.Status.REJECTED,
                'Conteúdo desatualizado.',
            )
        delay.assert_called_once_with(self.material.pk)

        remove_material_from_index(self.material.pk)
        delete.assert_called_once_with(self.material.pk)
        job = IngestionJob.objects.get(material=self.material)
        self.assertEqual(job.status, IngestionJob.Status.REMOVED)

    def set_active(self, active):
        with (
            patch.object(ingest_material, 'delay') as ingest,
            patch.object(remove_material_from_index, 'delay') as remove,
            self.captureOnCommitCallbacks(execute=True),
        ):
            set_material_active(self.material, active)
        return ingest, remove

    def test_deactivation_removes_from_index_without_deleting(self):
        self.approve()
        ingest, remove = self.set_active(False)
        remove.assert_called_once_with(self.material.pk)
        ingest.assert_not_called()
        self.material.refresh_from_db()
        self.assertFalse(self.material.active)
        self.assertEqual(self.material.status, Material.Status.APPROVED)
        self.assertTrue(self.material.file)

    def test_reactivation_sends_approved_material_back_to_the_queue(self):
        self.approve()
        self.set_active(False)
        ingest, remove = self.set_active(True)
        job = IngestionJob.objects.get(material=self.material)
        ingest.assert_called_once_with(job.pk)
        remove.assert_not_called()
        self.assertEqual(job.status, IngestionJob.Status.QUEUED)

    def test_reactivating_pending_material_does_not_index(self):
        self.set_active(False)
        ingest, remove = self.set_active(True)
        ingest.assert_not_called()
        remove.assert_not_called()

    def test_approving_disabled_material_waits_for_reactivation(self):
        self.set_active(False)
        delay = self.approve()
        delay.assert_not_called()

    @patch('apps.knowledge.tasks.extract_text')
    def test_material_disabled_in_the_queue_is_not_indexed(self, extract):
        self.approve()
        job = IngestionJob.objects.get(material=self.material)
        Material.objects.filter(pk=self.material.pk).update(active=False)
        ingest_material(job.pk)
        extract.assert_not_called()

    @patch('apps.knowledge.tasks.delete_material_chunks')
    @patch('apps.knowledge.tasks.replace_material_chunks')
    def test_material_disabled_during_indexing_leaves_the_index(
        self, replace, delete
    ):
        """A remoção rodou antes da gravação: a própria tarefa limpa."""
        self.approve()
        job = IngestionJob.objects.get(material=self.material)

        def disable_while_embedding(chunks):
            Material.objects.filter(pk=self.material.pk).update(active=False)
            return [[0.1, 0.2]] * len(chunks)

        with patch(
            'apps.knowledge.tasks.embed_texts',
            side_effect=disable_while_embedding,
        ):
            ingest_material(job.pk)

        replace.assert_called_once()
        delete.assert_called_once_with(self.material.pk)
        job.refresh_from_db()
        self.assertEqual(job.status, IngestionJob.Status.REMOVED)

    def test_deleting_material_removes_it_from_index(self):
        material_id = self.material.pk
        with (
            patch.object(remove_material_from_index, 'delay') as delay,
            self.captureOnCommitCallbacks(execute=True),
        ):
            self.material.delete()
        delay.assert_called_once_with(material_id)


@override_settings(STORAGES=IN_MEMORY_STORAGES)
class FictitiousMaterialsCommandTests(TestCase):
    """Comando que grava e indexa o conteúdo dos materiais fictícios."""

    def setUp(self):
        teacher = User.objects.create(username='prof.helena')
        teacher.groups.add(Group.objects.get(name=TEACHER_GROUP))
        subject = Subject.objects.create(
            code='FIC-LGPD101', name='Proteção de Dados e LGPD'
        )
        # Como nos dados fictícios: o caminho existe só no banco
        self.material = Material.objects.create(
            subject=subject,
            teacher=teacher,
            title='Apostila - Bases legais',
            kind=Material.Kind.DOCUMENT,
            file='materials/2026/11/lgpd-apostila-bases-legais.pdf',
            status=Material.Status.APPROVED,
            reviewed_by=User.objects.create(username='coord.marina'),
            reviewed_at=timezone.now(),
        )
        self.pending = Material.objects.create(
            subject=subject,
            teacher=teacher,
            title='Aula 1 - Introdução à LGPD',
            kind=Material.Kind.SLIDES,
            file='materials/2026/11/lgpd-aula1-slides.pdf',
        )

    def run_command(self, embed=None):
        """Roda o comando com embeddings e Qdrant simulados."""
        output = io.StringIO()
        embed = embed or (lambda chunks: [[0.1, 0.2]] * len(chunks))
        with (
            patch('apps.knowledge.tasks.replace_material_chunks') as replace,
            patch('apps.knowledge.tasks.embed_texts', side_effect=embed),
        ):
            call_command(
                'index_fictitious_materials', stdout=output, stderr=output
            )
        return output.getvalue(), replace

    def test_every_content_file_is_listed(self):
        files = {path.name for path in CONTENT_DIR.glob('*.md')}
        self.assertEqual(files, set(MATERIALS))
        for name in files:
            with self.subTest(file=name):
                self.assertTrue(
                    (CONTENT_DIR / name).read_text('utf-8').strip()
                )

    def test_command_stores_the_file_and_indexes_the_material(self):
        output, replace = self.run_command()

        self.material.refresh_from_db()
        self.assertTrue(
            self.material.file.name.endswith('lgpd-apostila-bases-legais.md')
        )
        with self.material.file.open('rb') as stored:
            self.assertIn('Legítimo interesse', stored.read().decode())
        material, chunks, vectors = replace.call_args.args
        self.assertEqual(material, self.material)
        self.assertIn('Proteção do crédito', '\n'.join(chunks))
        self.assertEqual(len(vectors), len(chunks))
        job = IngestionJob.objects.get(material=self.material)
        self.assertEqual(job.status, IngestionJob.Status.INDEXED)
        self.assertEqual(job.chunk_count, len(chunks))
        self.assertIn('1 material(is) indexado(s).', output)

    def test_running_again_keeps_a_single_copy_of_the_file(self):
        self.run_command()
        self.material.refresh_from_db()
        first = self.material.file.name
        storage = self.material.file.storage
        folder = first.rsplit('/', 1)[0]
        _, files_before = storage.listdir(folder)

        self.run_command()

        # O armazenamento em memória guarda arquivos dos outros testes,
        # então o nome pode mudar; o que conta é não sobrar cópia
        self.material.refresh_from_db()
        second = self.material.file.name
        self.assertTrue(storage.exists(second))
        if second != first:
            self.assertFalse(storage.exists(first))
        _, files_after = storage.listdir(folder)
        self.assertEqual(len(files_after), len(files_before))

    def test_material_not_approved_is_left_alone(self):
        output, replace = self.run_command()

        replace.assert_called_once()
        self.pending.refresh_from_db()
        self.assertEqual(
            self.pending.file.name, 'materials/2026/11/lgpd-aula1-slides.pdf'
        )
        self.assertFalse(
            IngestionJob.objects.filter(material=self.pending).exists()
        )
        self.assertIn('Aula 1 - Introdução à LGPD: sem material', output)

    def test_indexing_error_is_reported(self):
        def fail(chunks):
            raise ValueError('embeddings fora do ar')

        with self.assertRaisesMessage(CommandError, '1 material(is) com erro'):
            self.run_command(embed=fail)
        job = IngestionJob.objects.get(material=self.material)
        self.assertEqual(job.status, IngestionJob.Status.FAILED)
        self.assertEqual(job.error, 'embeddings fora do ar')

    def test_without_fictitious_data_the_command_fails(self):
        Material.objects.all().delete()
        with self.assertRaisesMessage(
            CommandError, 'Nenhum material fictício aprovado'
        ):
            self.run_command()
