from django import forms
from django.contrib.auth.forms import AuthenticationForm

from .models import Category, Task, User


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Логин",
        widget=forms.TextInput(
            attrs={
                "class": "field-input",
                "autocomplete": "username",
                "placeholder": "Введите логин",
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Пароль",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "field-input",
                "autocomplete": "current-password",
                "placeholder": "Введите пароль",
            }
        ),
    )


class RegisterForm(forms.Form):
    username = forms.CharField(
        label="Логин",
        max_length=150,
        widget=forms.TextInput(
            attrs={
                "class": "field-input",
                "autocomplete": "username",
                "placeholder": "Например, li_zhunda",
            }
        ),
    )
    nickname = forms.CharField(
        label="Отображаемое имя",
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "field-input",
                "placeholder": "Например, Ли Жуньда",
            }
        ),
    )
    password = forms.CharField(
        label="Пароль",
        min_length=6,
        widget=forms.PasswordInput(
            attrs={
                "class": "field-input",
                "autocomplete": "new-password",
                "placeholder": "Не менее 6 символов",
            }
        ),
    )
    password2 = forms.CharField(
        label="Повтор пароля",
        widget=forms.PasswordInput(
            attrs={
                "class": "field-input",
                "autocomplete": "new-password",
                "placeholder": "Повторите пароль",
            }
        ),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Пользователь с таким логином уже существует")
        return username

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get("password")
        password2 = cleaned.get("password2")
        if password and password2 and password != password2:
            self.add_error("password2", "Пароли не совпадают")
        return cleaned


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "category", "priority", "deadline"]
        labels = {
            "title": "Наименование",
            "description": "Описание",
            "category": "Категория",
            "priority": "Приоритет",
            "deadline": "Дедлайн",
        }
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "field-input",
                    "placeholder": "Например, подготовить отчёт",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "field-input field-textarea",
                    "rows": 4,
                    "placeholder": "Что нужно сделать и на что обратить внимание",
                }
            ),
            "category": forms.Select(attrs={"class": "field-input field-select"}),
            "priority": forms.Select(attrs={"class": "field-input field-select"}),
            "deadline": forms.DateTimeInput(
                attrs={"class": "field-input", "type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.order_by("name")
        self.fields["category"].empty_label = "Без категории"
        self.fields["deadline"].input_formats = ["%Y-%m-%dT%H:%M"]


class SubtaskForm(forms.Form):
    title = forms.CharField(
        label="Новая подзадача",
        max_length=200,
        widget=forms.TextInput(
            attrs={
                "class": "field-input",
                "placeholder": "Например, собрать результаты тестов",
            }
        ),
    )
    due_date = forms.DateTimeField(
        label="Срок",
        required=False,
        widget=forms.DateTimeInput(
            attrs={"class": "field-input", "type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
        input_formats=["%Y-%m-%dT%H:%M"],
    )
