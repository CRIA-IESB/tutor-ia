"""Relatório de tokens e custo do tutor, para validar a conta interna.

Uso: python manage.py usage_report --days 30 --projection 40000
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.chat.usage import usage_summary


class Command(BaseCommand):
    help = 'Mostra tokens e custo das interações e projeta o custo total.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            help='Só as interações dos últimos N dias (padrão: todas).',
        )
        parser.add_argument(
            '--projection',
            type=int,
            default=40_000,
            help='Nº de interações para projetar o custo (padrão: 40000).',
        )

    def handle(self, *args, **options):
        since = None
        if options['days']:
            since = timezone.now() - timedelta(days=options['days'])
        summary = usage_summary(since)
        projection = options['projection']
        lines = [
            f'Interações: {summary["interactions"]}',
            f'Tokens de entrada: {summary["total_input_tokens"]} '
            f'(média {summary["avg_input_tokens"]:.0f} por interação)',
            f'Tokens de saída: {summary["total_output_tokens"]} '
            f'(média {summary["avg_output_tokens"]:.0f} por interação)',
            f'Custo total: US$ {summary["total_cost_usd"]:.4f}',
            f'Custo médio por interação: US$ {summary["avg_cost_usd"]:.6f}',
            f'Projeção para {projection} interações: '
            f'US$ {summary["avg_cost_usd"] * projection:.2f}',
        ]
        self.stdout.write('\n'.join(lines))
