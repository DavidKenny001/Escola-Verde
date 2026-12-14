from django.apps import AppConfig
from django.db.models.signals import post_migrate

TIPOS_PADRAO = [
    ("Pilhas", "kg"),
    ("Vidro", "kg"),
    ("Luvas", "kg"),
    ("Resíduos de laboratório", "kg"),
    ("Material seco reciclável", "kg"),
]


def criar_tipos_padrao(sender, **kwargs):
    from .models import TipoMaterial
    if not TipoMaterial.objects.exists():
        for nome, unidade in TIPOS_PADRAO:
            TipoMaterial.objects.create(nome=nome, unidade=unidade)


def criar_grupo_bolsistas(sender, **kwargs):
    """Grupo 'Bolsistas': por enquanto só pode adicionar ações."""
    from django.contrib.auth.management import create_permissions
    from django.contrib.auth.models import Group, Permission
    create_permissions(sender, verbosity=0)
    grupo, _ = Group.objects.get_or_create(name="Bolsistas")
    perm = Permission.objects.filter(content_type__app_label="core", codename="add_publicacao").first()
    if perm:
        grupo.permissions.add(perm)


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        post_migrate.connect(criar_tipos_padrao, sender=self)
        post_migrate.connect(criar_grupo_bolsistas, sender=self)
