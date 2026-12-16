"""Rotas da API do aluno, todas em /api/ (ver docs/api.md)."""

from django.urls import path

from . import views

app_name = 'api'

urlpatterns = [
    path('auth/session/', views.session, name='session'),
    path('auth/login/', views.login_view, name='login'),
    path('auth/logout/', views.logout_view, name='logout'),
    path('credits/', views.credits, name='credits'),
    path('subjects/', views.subjects, name='subjects'),
    path(
        'subjects/<int:subject_id>/conversations/',
        views.subject_conversations,
        name='subject-conversations',
    ),
    path(
        'conversations/<int:conversation_id>/',
        views.conversation_detail,
        name='conversation',
    ),
    path(
        'conversations/<int:conversation_id>/questions/',
        views.questions,
        name='questions',
    ),
    path(
        'conversations/<int:conversation_id>/messages/<str:message_id>/'
        'rating/',
        views.rating,
        name='rating',
    ),
]
