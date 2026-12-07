from django.contrib.auth import views as auth_views
from django.urls import path

from . import views
from .forms import LoginForm

app_name = "core"

urlpatterns = [
    path("", views.index, name="index"),
    path("indicadores/", views.indicadores, name="indicadores"),
    path("entrar/", auth_views.LoginView.as_view(
        template_name="core/formulario.html",
        redirect_authenticated_user=True,
        authentication_form=LoginForm,
        extra_context={"titulo": "Entrar", "botao": "Entrar"},
    ), name="entrar"),
    path("sair/", auth_views.LogoutView.as_view(), name="sair"),
    path("novidades/", views.novidades, name="novidades"),
    path("novidades/<int:pk>/", views.novidade, name="novidade"),
    path("painel/", views.painel, name="painel"),
    path("painel/nova/", views.publicacao_nova, name="publicacao_nova"),
    path("painel/<int:pk>/editar/", views.publicacao_editar, name="publicacao_editar"),
    path("painel/<int:pk>/excluir/", views.publicacao_excluir, name="publicacao_excluir"),
    path("painel/coletas/", views.coletas, name="coletas"),
    path("painel/coletas/nova/", views.coleta_salvar, name="coleta_nova"),
    path("painel/coletas/<int:pk>/editar/", views.coleta_salvar, name="coleta_editar"),
    path("painel/coletas/<int:pk>/excluir/", views.coleta_excluir, name="coleta_excluir"),
    path("painel/coletas/tipo/", views.tipo_novo, name="tipo_novo"),
    path("painel/bolsista/", views.bolsista_novo, name="bolsista_novo"),
    path("painel/administrador/", views.administrador_novo, name="administrador_novo"),
]