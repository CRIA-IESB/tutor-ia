"""Extração do texto dos materiais dos professores."""

import io
import os

from apps.materials.models import Material
from apps.speech.models import Transcription


class ExtractionError(Exception):
    """O texto do material não pôde ser extraído."""


def extract_text(material):
    """Devolve o texto do material em Markdown.

    Gravações de aula usam o texto da transcrição feita pelo Whisper; os
    demais arquivos (PDF, slides, documentos) passam pelo MarkItDown.
    """
    if material.kind == Material.Kind.LECTURE_RECORDING:
        transcription = Transcription.objects.filter(
            material=material, status=Transcription.Status.DONE
        ).first()
        if transcription is None:
            raise ExtractionError('A transcrição da aula ainda não terminou.')
        return transcription.text

    # Importado aqui para não pesar no processo web, que só enfileira tarefas
    from markitdown import MarkItDown, StreamInfo

    filename = os.path.basename(material.file.name)
    with material.file.open('rb') as file:
        # O MarkItDown precisa de um arquivo que permita voltar ao início
        content = io.BytesIO(file.read())
    try:
        result = MarkItDown().convert_stream(
            content,
            stream_info=StreamInfo(
                filename=filename, extension=os.path.splitext(filename)[1]
            ),
        )
    except Exception as error:
        raise ExtractionError(f'Não foi possível ler {filename}: {error}')
    return result.markdown
