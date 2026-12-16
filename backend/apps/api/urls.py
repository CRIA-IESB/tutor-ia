"""Rotas da API do aluno, todas em /api/ (ver docs/api.md)."""

from django.urls import path

from . import teacher, views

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
    path(
        'conversations/<int:conversation_id>/messages/<str:message_id>/help/',
        views.help_request,
        name='help',
    ),
    # Professor: fila de dúvidas da turma (S3-03)
    path('teacher/alerts/', teacher.alerts, name='teacher-alerts'),
    path(
        'teacher/alerts/<int:alert_id>/',
        teacher.alert_detail,
        name='teacher-alert',
    ),
    path(
        'teacher/alerts/<int:alert_id>/reply/',
        teacher.alert_reply,
        name='teacher-alert-reply',
    ),
    path(
        'teacher/alerts/<int:alert_id>/resolve/',
        teacher.alert_resolve,
        name='teacher-alert-resolve',
    ),
]
