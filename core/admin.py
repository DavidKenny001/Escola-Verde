from django.contrib import admin

from .models import Coleta, FotoPublicacao, Publicacao, TipoMaterial


class FotoInline(admin.TabularInline):
    model = FotoPublicacao
    extra = 1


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