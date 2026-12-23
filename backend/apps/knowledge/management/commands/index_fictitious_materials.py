"""Põe conteúdo de verdade nos materiais fictícios e indexa no RAG.

Os dados fictícios criam os materiais só no banco: os arquivos não
existem e nada vai para o Qdrant, então o tutor recusa toda pergunta
das matérias FIC-*. Este comando grava um texto fictício no arquivo de
cada material da lista e roda a indexação de verdade (extração, divisão
em trechos, embeddings e Qdrant), sem passar pela fila.

Uso: python manage.py index_fictitious_materials
"""

from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from apps.knowledge.models import IngestionJob
from apps.knowledge.tasks import ingest_material
from apps.materials.models import Material

CONTENT_DIR = Path(__file__).resolve().parents[2] / 'fictitious_materials'

# Arquivo de conteúdo -> (código da matéria, título do material), como
# estão em docker/sqlserver/dados-ficticios/01_dados_ficticios.sql.
# Ficam de fora as gravações de aula (dependem da transcrição), o
# material com erro de indexação e os pendentes e recusados
MATERIALS = {
    'lgpd-aula1-slides.md': ('FIC-LGPD101', 'Aula 1 - Introdução à LGPD'),
    'lgpd-apostila-bases-legais.md': (
        'FIC-LGPD101',
        'Apostila - Bases legais',
    ),
    'lgpd-atividade1.md': (
        'FIC-LGPD101',
        'Atividade 1 - Casos de tratamento',
    ),
    'alg-aula1-slides.md': ('FIC-ALG101', 'Aula 1 - Variáveis e tipos'),
    'alg-lista1.md': ('FIC-ALG101', 'Lista de exercícios 1'),
    'est-aula1-slides.md': ('FIC-EST101', 'Aula 1 - Estatística descritiva'),
    'est-apostila-probabilidade.md': (
        'FIC-EST101',
        'Apostila - Probabilidade',
    ),
}


class Command(BaseCommand):
    help = 'Grava e indexa o conteúdo dos materiais fictícios (FIC-*).'

    def handle(self, *args, **options):
        indexed = 0
        failed = 0
        for filename, (code, title) in MATERIALS.items():
            material = Material.objects.filter(
                subject__code=code,
                title=title,
                status=Material.Status.APPROVED,
                active=True,
            ).first()
            label = f'{code} · {title}'
            if material is None:
                self.stdout.write(f'{label}: sem material aprovado, pulado')
                continue

            content = (CONTENT_DIR / filename).read_bytes()
            # Ao rodar de novo, a cópia anterior sai do armazenamento
            storage = material.file.storage
            previous = material.file.name
            if previous and storage.exists(previous):
                storage.delete(previous)
            material.file.save(filename, ContentFile(content))
            job, _ = IngestionJob.objects.update_or_create(
                material=material,
                defaults={'status': IngestionJob.Status.QUEUED, 'error': ''},
            )
            try:
                ingest_material(job.pk)
            except Exception as error:
                # O erro já ficou gravado na indexação do material
                failed += 1
                self.stderr.write(f'{label}: erro na indexação ({error})')
                continue
            job.refresh_from_db()
            indexed += 1
            self.stdout.write(f'{label}: {job.chunk_count} trecho(s)')

        if not indexed and not failed:
            raise CommandError(
                'Nenhum material fictício aprovado foi encontrado. Carregue '
                'os dados fictícios antes de rodar este comando.'
            )
        if failed:
            raise CommandError(f'{failed} material(is) com erro na indexação.')
        self.stdout.write(
            self.style.SUCCESS(f'{indexed} material(is) indexado(s).')
        )
