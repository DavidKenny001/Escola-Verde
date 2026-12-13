from urllib.parse import urlparse

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import Group, User

from .models import Coleta, FotoPublicacao, Publicacao, TipoMaterial


class CadastroForm(UserCreationForm):
    first_name = forms.CharField(label="Nome", max_length=150)
    email = forms.EmailField(label="E-mail")

    class Meta:
        model = User
        fields = ("username", "first_name", "email")


class AdministradorForm(CadastroForm):
    """Cria um usuário com papel de administrador (is_staff)."""

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_staff = True
        if commit:
            user.save()
        return user


class PublicacaoForm(forms.ModelForm):
    class Meta:
        model = Publicacao
        fields = ("titulo", "tipo", "data_acao", "local", "pessoas_atendidas", "texto", "imagem", "video_url")
        widgets = {"data_acao": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def clean_video_url(self):
        url = self.cleaned_data.get("video_url", "")
        if url and (urlparse(url).hostname or "").lower() not in {
                "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}:
            raise forms.ValidationError("Use um link do YouTube (youtube.com ou youtu.be).")
        return url


class FotoForm(forms.ModelForm):
    class Meta:
        model = FotoPublicacao
        fields = ("imagem", "legenda")

    def clean_imagem(self):
        img = self.cleaned_data.get("imagem")
        if img and getattr(img, "size", 0) > 10 * 1024 * 1024:
            raise forms.ValidationError("Cada foto deve ter no máximo 10 MB.")
        return img


FotoFormSet = forms.inlineformset_factory(
    Publicacao,
    FotoPublicacao,
    form=FotoForm,
    extra=5,
    max_num=5,
    validate_max=True,
    can_delete=True,
)


class TipoMaterialForm(forms.ModelForm):
    class Meta:
        model = TipoMaterial
        fields = ("nome", "unidade")


class ColetaForm(forms.ModelForm):
    class Meta:
        model = Coleta
        fields = ("tipo", "data_coleta", "quantidade", "destinacao", "certificado", "observacoes")
        widgets = {
            "data_coleta": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "observacoes": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_certificado(self):
        c = self.cleaned_data.get("certificado")
        if c and getattr(c, "size", 0) > 10 * 1024 * 1024:
            raise forms.ValidationError("O certificado deve ter no máximo 10 MB.")
        return c


class BolsistaForm(UserCreationForm):
    """Conta de bolsista: criada por um administrador; o e-mail é o usuário de acesso."""
    first_name = forms.CharField(label="Nome do bolsista", max_length=150)
    email = forms.EmailField(label="E-mail (será o usuário de acesso)")

    class Meta:
        model = User
        fields = ("first_name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if len(email) > 150:
            raise forms.ValidationError("E-mail muito longo.")
        if User.objects.filter(username__iexact=email).exists() or User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Já existe uma conta com este e-mail.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email
        if commit:
            user.save()
            user.groups.add(Group.objects.get_or_create(name="Bolsistas")[0])
        return user


class LoginForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        "inactive": "Esta conta está desativada. Procure a coordenação do programa.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Usuário ou e-mail"

    def clean_username(self):
        u = self.cleaned_data["username"].strip()
        return u.lower() if "@" in u else u