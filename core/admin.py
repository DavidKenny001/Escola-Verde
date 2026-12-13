from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Coleta, FotoPublicacao, Publicacao, TipoMaterial

User = get_user_model()


class FotoInline(admin.TabularInline):
    model = FotoPublicacao
    extra = 5
    max_num = 5


@admin.register(Publicacao)
class PublicacaoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "tipo", "data_acao", "local", "pessoas_atendidas")
    list_filter = ("tipo", "data_acao")
    search_fields = ("titulo", "local", "texto")
    inlines = [FotoInline]


@admin.register(Coleta)
class ColetaAdmin(admin.ModelAdmin):
    list_display = ("tipo", "data_coleta", "quantidade", "destinacao")
    list_filter = ("tipo", "data_coleta")
    search_fields = ("destinacao", "observacoes")


@admin.register(TipoMaterial)
class TipoMaterialAdmin(admin.ModelAdmin):
    list_display = ("nome", "unidade")


@admin.action(description="Desativar usuários selecionados")
def desativar_usuarios(modeladmin, request, queryset):
    queryset.exclude(pk=request.user.pk).update(is_active=False)


@admin.action(description="Reativar usuários selecionados")
def reativar_usuarios(modeladmin, request, queryset):
    queryset.update(is_active=True)


admin.site.unregister(User)


@admin.register(User)
class UsuarioAdmin(BaseUserAdmin):
    list_display = ("username", "first_name", "email", "is_active", "is_staff", "grupos_texto")
    list_filter = ("is_active", "is_staff", "groups")
    actions = [desativar_usuarios, reativar_usuarios]

    @admin.display(description="Grupos")
    def grupos_texto(self, obj):
        return ", ".join(obj.groups.values_list("name", flat=True)) or "—"