from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model, views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Sum
from django.db.models.functions import ExtractMonth, ExtractYear
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import (
    AdministradorForm,
    BolsistaForm,
    ColetaForm,
    FotoFormSet,
    LoginForm,
    PublicacaoForm,
    TipoMaterialForm,
)
from .models import Coleta, Publicacao, TipoMaterial

User = get_user_model()

MESES_PT = [
    (1, "Janeiro"),
    (2, "Fevereiro"),
    (3, "Março"),
    (4, "Abril"),
    (5, "Maio"),
    (6, "Junho"),
    (7, "Julho"),
    (8, "Agosto"),
    (9, "Setembro"),
    (10, "Outubro"),
    (11, "Novembro"),
    (12, "Dezembro"),
]

MESES_SIGLAS = {
    1: "Jan", 2: "Fev", 3: "Mar", 4: "Abr", 5: "Mai", 6: "Jun",
    7: "Jul", 8: "Ago", 9: "Set", 10: "Out", 11: "Nov", 12: "Dez",
}

PALETA_GRAFICO = [
    "#0f4d1b",
    "#1b6326",
    "#4c9a1a",
    "#a8741c",
    "#4a5a4c",
    "#6f8f5e",
    "#7a4f0a",
]


class EquipeLoginView(auth_views.LoginView):
    template_name = "core/formulario.html"
    redirect_authenticated_user = True
    authentication_form = LoginForm
    extra_context = {"titulo": "Entrar", "botao": "Entrar"}

    def get_success_url(self):
        next_url = self.get_redirect_url()
        if next_url:
            return next_url
        if self.request.user.is_staff:
            return reverse("core:painel")
        if self.request.user.has_perm("core.add_publicacao"):
            return reverse("core:publicacao_nova")
        return reverse("core:index")


def somente_admin(view):
    """Exige login ativo e papel de administrador (is_staff)."""
    @login_required
    @wraps(view)
    def _view(request, *args, **kwargs):
        if not (request.user.is_active and request.user.is_staff):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return _view


def pode_adicionar_acao(view):
    """Administradores e bolsistas ativos (permissão de adicionar ações)."""
    @login_required
    @wraps(view)
    def _view(request, *args, **kwargs):
        u = request.user
        if not u.is_active or not (u.is_staff or u.has_perm("core.add_publicacao")):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return _view


def _formulario(request, form, titulo, botao, **extra):
    return render(request, "core/formulario.html", {"form": form, "titulo": titulo, "botao": botao, **extra})


def _paginar(request, qs, por_pagina=10, param="page"):
    return Paginator(qs, por_pagina).get_page(request.GET.get(param))


def _filtrar_coletas(request):
    qs = Coleta.objects.select_related("tipo", "registrado_por")
    tipo = request.GET.get("tipo", "").strip()
    ano = request.GET.get("ano", "").strip()
    mes = request.GET.get("mes", "").strip()

    filtros_ativos = []
    tipos_qs = TipoMaterial.objects.all()

    if tipo.isdigit():
        qs = qs.filter(tipo_id=int(tipo))
        mat = tipos_qs.filter(pk=int(tipo)).first()
        if mat:
            filtros_ativos.append(f"Material: {mat.nome}")

    if ano.isdigit():
        qs = qs.filter(data_coleta__year=int(ano))
        filtros_ativos.append(f"Ano: {ano}")

    if mes.isdigit() and 1 <= int(mes) <= 12:
        qs = qs.filter(data_coleta__month=int(mes))
        nome_mes = dict(MESES_PT).get(int(mes), mes)
        filtros_ativos.append(f"Mês: {nome_mes}")

    unidades = dict(TipoMaterial.UNIDADES)
    brutos = list(
        qs.values("tipo__nome", "tipo__unidade")
        .annotate(total=Sum("quantidade"))
        .order_by("-total", "tipo__nome")
    )

    max_por_unidade = {}
    for item in brutos:
        u = item["tipo__unidade"]
        val = float(item["total"] or 0)
        if val > max_por_unidade.get(u, 0):
            max_por_unidade[u] = val

    totais = []
    for item in brutos:
        u = item["tipo__unidade"]
        val = float(item["total"] or 0)
        topo = max_por_unidade.get(u, 0)
        pct = round((val / topo) * 100) if topo > 0 else 0
        totais.append({
            "nome": item["tipo__nome"],
            "total": item["total"],
            "unidade": unidades[u],
            "percentual": max(pct, 4) if val > 0 else 0,
        })

    qs_kg = qs.filter(tipo__unidade="kg")
    total_kg = qs_kg.aggregate(t=Sum("quantidade"))["t"] or Decimal("0")

    # Dados para o gráfico de pizza (materiais em kg)
    pizza_materiais = []
    total_kg_float = float(total_kg)
    if total_kg_float > 0:
        brutos_kg = [b for b in brutos if b["tipo__unidade"] == "kg" and float(b["total"] or 0) > 0]
        for idx, item in enumerate(brutos_kg):
            val = float(item["total"] or 0)
            pct = round((val / total_kg_float) * 100, 1)
            pizza_materiais.append({
                "nome": item["tipo__nome"],
                "total": round(val, 2),
                "percentual": pct,
                "cor": PALETA_GRAFICO[idx % len(PALETA_GRAFICO)],
            })

    # Dados para o gráfico de evolução (por mês ou por ano)
    serie_coletas = []
    serie_titulo = "Evolução mensal (kg)"
    if total_kg_float > 0:
        anos_filtrados = list(qs_kg.dates("data_coleta", "year", order="ASC"))
        if ano.isdigit() or len(anos_filtrados) <= 1:
            serie_titulo = f"Coletas por mês em {ano} (kg)" if ano.isdigit() else "Coletas por mês (kg)"
            por_mes = {
                r["m"]: float(r["total"] or 0)
                for r in qs_kg.annotate(m=ExtractMonth("data_coleta")).values("m").annotate(total=Sum("quantidade"))
            }
            topo_serie = max(por_mes.values()) if por_mes else 0
            for num, nome_completo in MESES_PT:
                val = por_mes.get(num, 0)
                pct = round((val / topo_serie) * 100) if topo_serie > 0 and val > 0 else 0
                serie_coletas.append({
                    "rotulo": MESES_SIGLAS[num],
                    "rotulo_completo": nome_completo,
                    "total": round(val, 2),
                    "percentual": max(pct, 6) if val > 0 else 0,
                })
        else:
            serie_titulo = "Coletas por ano (kg)"
            por_ano = list(
                qs_kg.annotate(y=ExtractYear("data_coleta"))
                .values("y")
                .annotate(total=Sum("quantidade"))
                .order_by("y")
            )
            topo_serie = max((float(r["total"] or 0) for r in por_ano), default=0)
            for r in por_ano:
                val = float(r["total"] or 0)
                pct = round((val / topo_serie) * 100) if topo_serie > 0 and val > 0 else 0
                serie_coletas.append({
                    "rotulo": str(r["y"]),
                    "rotulo_completo": f"Ano {r['y']}",
                    "total": round(val, 2),
                    "percentual": max(pct, 6) if val > 0 else 0,
                })

    anos = [d.year for d in Coleta.objects.dates("data_coleta", "year", order="DESC")]

    return {
        "coletas_qs": qs,
        "totais": totais,
        "total_residuos_kg": total_kg,
        "total_coletas_qtd": qs.count(),
        "total_com_certificado": qs.exclude(certificado="").count(),
        "pizza_materiais": pizza_materiais,
        "serie_coletas": serie_coletas,
        "serie_titulo": serie_titulo,
        "anos": anos,
        "tipos": tipos_qs,
        "meses": MESES_PT,
        "tipo_sel": tipo,
        "ano_sel": ano,
        "mes_sel": mes,
        "tem_filtro": bool(filtros_ativos),
        "filtros_ativos": filtros_ativos,
    }


def _resumo_acoes(qs=None):
    base = qs if qs is not None else Publicacao.objects.all()
    agregado = base.aggregate(total=Count("id"), pessoas=Sum("pessoas_atendidas"))
    total_acoes = agregado["total"] or 0
    total_pessoas = agregado["pessoas"] or 0

    contagens = {
        row["tipo"]: row["total"]
        for row in base.values("tipo").annotate(total=Count("id"))
    }

    por_tipo = []
    for chave, rotulo in Publicacao.TIPOS_ACAO:
        qtd = contagens.get(chave, 0)
        if qtd > 0 or total_acoes == 0:
            pct = round((qtd / total_acoes) * 100) if total_acoes > 0 else 0
            por_tipo.append({
                "chave": chave,
                "nome": rotulo,
                "total": qtd,
                "percentual": max(pct, 4) if qtd > 0 else 0,
            })

    return {
        "total_acoes": total_acoes,
        "total_pessoas": total_pessoas,
        "total_escolas": contagens.get("escola", 0),
        "total_palestras": contagens.get("palestra", 0),
        "por_tipo": por_tipo,
    }


def _filtrar_acoes(request, prefixo=""):
    qs = Publicacao.objects.select_related("autor")
    tipo = request.GET.get(f"{prefixo}tipo", "").strip()
    ano = request.GET.get(f"{prefixo}ano", "").strip()
    mes = request.GET.get(f"{prefixo}mes", "").strip()

    filtros_ativos = []
    mapa_tipos = dict(Publicacao.TIPOS_ACAO)

    if tipo in mapa_tipos:
        qs = qs.filter(tipo=tipo)
        filtros_ativos.append(f"Tipo: {mapa_tipos[tipo]}")

    if ano.isdigit():
        qs = qs.filter(data_acao__year=int(ano))
        filtros_ativos.append(f"Ano: {ano}")

    if mes.isdigit() and 1 <= int(mes) <= 12:
        qs = qs.filter(data_acao__month=int(mes))
        nome_mes = dict(MESES_PT).get(int(mes), mes)
        filtros_ativos.append(f"Mês: {nome_mes}")

    resumo = _resumo_acoes(qs)
    anos_acoes = [d.year for d in Publicacao.objects.dates("data_acao", "year", order="DESC")]

    return {
        "acoes_qs": qs,
        "tipos_acao": Publicacao.TIPOS_ACAO,
        "anos_acoes": anos_acoes,
        "meses": MESES_PT,
        "a_tipo_sel": tipo,
        "a_ano_sel": ano,
        "a_mes_sel": mes,
        "a_tem_filtro": bool(filtros_ativos),
        "a_filtros_ativos": filtros_ativos,
        **resumo,
    }


def index(request):
    acoes = _resumo_acoes()
    total_kg = Coleta.objects.filter(tipo__unidade="kg").aggregate(t=Sum("quantidade"))["t"] or Decimal("0")
    return render(request, "core/index.html", {
        "total_acoes": acoes["total_acoes"],
        "total_pessoas": acoes["total_pessoas"],
        "total_residuos_kg": total_kg,
    })


def indicadores(request):
    dados_coletas = _filtrar_coletas(request)
    dados_acoes = _resumo_acoes()
    page_coletas = _paginar(request, dados_coletas["coletas_qs"], por_pagina=10)
    return render(request, "core/indicadores.html", {
        **dados_coletas,
        **dados_acoes,
        "coletas": page_coletas,
        "page_obj": page_coletas,
    })


def novidades(request):
    dados = _filtrar_acoes(request)
    page_obj = _paginar(request, dados["acoes_qs"], por_pagina=8)
    return render(request, "core/novidades.html", {
        **dados,
        "publicacoes": page_obj,
        "page_obj": page_obj,
        "anos": dados["anos_acoes"],
        "tipo_sel": dados["a_tipo_sel"],
        "ano_sel": dados["a_ano_sel"],
        "mes_sel": dados["a_mes_sel"],
        "tem_filtro": dados["a_tem_filtro"],
        "filtros_ativos": dados["a_filtros_ativos"],
    })


def novidade(request, pk):
    return render(request, "core/novidade.html", {"p": get_object_or_404(Publicacao, pk=pk)})


@somente_admin
def painel(request):
    dados_coletas = _filtrar_coletas(request)
    dados_acoes = _filtrar_acoes(request, prefixo="a_")
    page_acoes = _paginar(request, dados_acoes["acoes_qs"], por_pagina=8, param="a_page")
    coletas_recentes = dados_coletas["coletas_qs"][:6]
    bolsistas_ativos = User.objects.filter(groups__name="Bolsistas", is_active=True).order_by("first_name", "email")

    return render(request, "core/painel.html", {
        **dados_coletas,
        **dados_acoes,
        "coletas_recentes": coletas_recentes,
        "publicacoes": page_acoes,
        "page_obj": page_acoes,
        "bolsistas_ativos": bolsistas_ativos,
    })


@somente_admin
def acoes_painel(request):
    dados = _filtrar_acoes(request)
    page_obj = _paginar(request, dados["acoes_qs"], por_pagina=12)
    return render(request, "core/acoes.html", {
        **dados,
        "publicacoes": page_obj,
        "page_obj": page_obj,
        "tipo_sel": dados["a_tipo_sel"],
        "ano_sel": dados["a_ano_sel"],
        "mes_sel": dados["a_mes_sel"],
        "tem_filtro": dados["a_tem_filtro"],
        "filtros_ativos": dados["a_filtros_ativos"],
    })


def _salvar_acao(request, obj=None):
    form = PublicacaoForm(request.POST or None, request.FILES or None, instance=obj)
    fotos = FotoFormSet(request.POST or None, request.FILES or None, instance=obj)
    if form.is_valid() and fotos.is_valid():
        p = form.save(commit=False)
        if not p.autor_id:
            p.autor = request.user
        p.save()
        fotos.instance = p
        fotos.save()
        messages.success(request, "Ação salva.")
        return redirect("core:acoes_painel" if request.user.is_staff else "core:novidades")
    return _formulario(request, form, "Editar ação" if obj else "Nova ação", "Salvar", fotos=fotos)


@somente_admin
def publicacao_excluir(request, pk):
    obj = get_object_or_404(Publicacao, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Ação excluída.")
        return redirect("core:acoes_painel")
    return _formulario(request, None, f"Excluir “{obj.titulo}”?", "Excluir", aviso="Esta ação não pode ser desfeita.")


@login_required
def administrador_novo(request):
    if not (request.user.is_active and request.user.is_superuser):
        raise PermissionDenied
    form = AdministradorForm(request.POST or None)
    if form.is_valid():
        u = form.save()
        messages.success(request, f"Administrador “{u.username}” criado.")
        return redirect("core:painel")
    return _formulario(request, form, "Novo administrador", "Criar administrador")


@somente_admin
def coletas(request):
    dados = _filtrar_coletas(request)
    page_obj = _paginar(request, dados["coletas_qs"], por_pagina=12)
    return render(request, "core/coletas.html", {
        **dados,
        "coletas": page_obj,
        "page_obj": page_obj,
    })


@somente_admin
def coleta_salvar(request, pk=None):
    obj = get_object_or_404(Coleta, pk=pk) if pk else None
    form = ColetaForm(request.POST or None, request.FILES or None, instance=obj)
    if form.is_valid():
        c = form.save(commit=False)
        if not c.registrado_por_id:
            c.registrado_por = request.user
        c.save()
        messages.success(request, "Coleta salva.")
        return redirect("core:coletas")
    return _formulario(request, form, "Editar coleta" if obj else "Nova coleta", "Salvar")


@somente_admin
def coleta_excluir(request, pk):
    obj = get_object_or_404(Coleta, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Coleta excluída.")
        return redirect("core:coletas")
    return _formulario(
        request, None, f"Excluir a coleta de {obj.tipo} em {obj.data_coleta:%d/%m/%Y}?", "Excluir",
        aviso="Esta ação não pode ser desfeita.",
    )


@somente_admin
def tipo_novo(request):
    form = TipoMaterialForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Tipo de material criado.")
        return redirect("core:coletas")
    return _formulario(request, form, "Novo tipo de material", "Criar")


@pode_adicionar_acao
def publicacao_nova(request):
    return _salvar_acao(request)


@somente_admin
def publicacao_editar(request, pk):
    return _salvar_acao(request, get_object_or_404(Publicacao, pk=pk))


@somente_admin
def bolsista_novo(request):
    mostrar_inativos = request.GET.get("inativos") == "1"
    bolsistas_base = User.objects.filter(groups__name="Bolsistas", is_staff=False)
    total_ativos = bolsistas_base.filter(is_active=True).count()
    total_inativos = bolsistas_base.filter(is_active=False).count()

    bolsistas = bolsistas_base if mostrar_inativos else bolsistas_base.filter(is_active=True)
    bolsistas = bolsistas.order_by("-is_active", "first_name", "email")

    form = BolsistaForm(request.POST or None)
    if form.is_valid():
        u = form.save()
        messages.success(request, f"Conta do bolsista criada. Usuário de acesso: {u.username}. Repasse a senha a ele.")
        return redirect("core:bolsista_novo")

    return render(request, "core/bolsistas.html", {
        "form": form,
        "bolsistas": bolsistas,
        "mostrar_inativos": mostrar_inativos,
        "total_ativos": total_ativos,
        "total_inativos": total_inativos,
    })


@somente_admin
@require_POST
def bolsista_alternar_ativo(request, pk):
    bolsista = get_object_or_404(User, pk=pk, groups__name="Bolsistas", is_staff=False)
    bolsista.is_active = not bolsista.is_active
    bolsista.save(update_fields=["is_active"])
    estado = "reativado" if bolsista.is_active else "desativado"
    messages.success(request, f"Bolsista “{bolsista.first_name or bolsista.username}” {estado}. O histórico foi preservado.")
    destino = reverse("core:bolsista_novo")
    if request.POST.get("inativos") == "1":
        destino += "?inativos=1"
    return redirect(destino)