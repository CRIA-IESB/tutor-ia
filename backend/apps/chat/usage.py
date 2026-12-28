"""Tokens e custo das interações com o tutor, para a conta interna."""

from decimal import Decimal

from django.conf import settings
from django.db.models import Avg, Count, Sum

from .models import InteractionUsage

MILLION = Decimal(1_000_000)


def interaction_cost(input_tokens, output_tokens):
    """Custo em dólares, com o preço por milhão de tokens configurado."""
    cost = (
        input_tokens * settings.LLM_PRICE_INPUT_PER_MTOK
        + output_tokens * settings.LLM_PRICE_OUTPUT_PER_MTOK
    ) / MILLION
    return cost.quantize(Decimal('0.000001'))


def record_usage(conversation, message_id, completion, check=None):
    """Registra os tokens e o custo da resposta do tutor.

    check é a chamada curta que decide se a fala continua a conversa
    (follow_up.py), quando houve: os tokens dela somam na interação.
    """
    input_tokens = completion.input_tokens
    output_tokens = completion.output_tokens
    if check:
        input_tokens += check.input_tokens
        output_tokens += check.output_tokens
    return InteractionUsage.objects.create(
        conversation=conversation,
        message_id=str(message_id),
        model=completion.model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=interaction_cost(input_tokens, output_tokens),
    )


def usage_summary(since=None):
    """Totais e médias das interações, desde a data (ou de todas)."""
    usages = InteractionUsage.objects.all()
    if since is not None:
        usages = usages.filter(created_at__gte=since)
    summary = usages.aggregate(
        interactions=Count('id'),
        total_input_tokens=Sum('input_tokens'),
        total_output_tokens=Sum('output_tokens'),
        total_cost_usd=Sum('cost_usd'),
        avg_input_tokens=Avg('input_tokens'),
        avg_output_tokens=Avg('output_tokens'),
        avg_cost_usd=Avg('cost_usd'),
    )
    # Sem interações, as somas e médias vêm vazias
    return {key: value or 0 for key, value in summary.items()}
