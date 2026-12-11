from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.forms import AuthenticationForm
from django.forms import ModelForm
from django import forms
class CreationUserForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'password1', 'password2']
        labels={
            'first_name':'Nom',
            'last_name':'Prénom', 
            'password1':'Mots de pass', 
            'password2':'Confirmation mot de pass'
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['first_name'].widget.attrs.update({
            "placeholder":"Entrez votre nom :",
            'class':'InscriptionForm_nom'
        })
        self.fields['last_name'].widget.attrs.update({
            "placeholder":"Entrez votre prénom :",
            'class':'InscriptionForm_prenom'
        })
        self.fields['email'].widget.attrs.update({
            "placeholder":"exemple@gmail.com",
            'class':'InscriptionForm_email'
        })
        self.fields['password1'].widget.attrs.update({
            "placeholder":"Créer un mot de pass",
            'class':'InscriptionForm_password'
        })
        self.fields['password2'].widget.attrs.update({
            "placeholder":"confirmer votre mot de pass",
            'class':'InscriptionForm_password'
        })

        self.fields['password1'].help_text=""
        self.fields['password2'].help_text=""

    def clean_email(self):
        email = self.cleaned_data['email']
        email_existe = User.objects.filter(email=email).exists()
        if email_existe:
            raise forms.ValidationError("Cet email est déjà utilisé, veuillez essayer un autre")
        else:
            return email
    def clean(self):
        cleaned_data = super().clean()
        # Recupere les noms sans provoquer d'erreur si un champ est vide.
        nom = (cleaned_data.get('first_name') or '').strip()
        prenom = (cleaned_data.get('last_name') or '').strip()

        # Verifie que le nom et le prenom ne sont pas identiques.
        if (nom and prenom) and (nom.lower() == prenom.lower()):
            raise forms.ValidationError("Le nom et le prénom doivent être différents.")

        # Retourne les donnees validees au formulaire Django.
        else : 
            return cleaned_data

    # Copie l'email dans username avant d'enregistrer l'utilisateur.
    def save(self, commit=True):
        # Prepare l'utilisateur sans l'enregistrer immediatement en base.
        user = super().save(commit=False)

        # Utilise l'adresse email comme valeur du champ username obligatoire de User.
        user.username = self.cleaned_data['email']

        # Enregistre l'utilisateur uniquement si commit vaut True.
        if commit:
            user.save()

        # Retourne l'utilisateur cree ou prepare.
        return user

# le formulare de connection
class ConnectionUserForm(AuthenticationForm):
    # Personnalise l'affichage des champs generes par AuthenticationForm.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Affiche Email a l'utilisateur tout en conservant username en interne.
        self.fields['username'].label = 'Email'
        self.fields['username'].widget.attrs.update({
            'placeholder':'exemple@gmail.com',
        })

        # Affiche le libelle et le placeholder du champ mot de passe.
        self.fields['password'].label = 'Mot de passe'
        self.fields['password'].widget.attrs.update({
            'placeholder':'Entrez votre mot de passe',
        })
from django.contrib.auth.forms import PasswordChangeForm
class ChangePassWordForm(PasswordChangeForm):
    old_password=forms.CharField(
        label="Votre ancien mot de pass",
        widget=forms.PasswordInput(attrs={
            "placeholder":"Ancien mot de pass"
        })
    )
    new_password1=forms.CharField(
        label="Votre nouveau mot de pass",
        widget=forms.PasswordInput(attrs={
            "placeholder":"Entrez le nouveau de pass"
        })
    )
    new_password2=forms.CharField(label="Confirmer votre mot de pass",
        widget=forms.PasswordInput(attrs={
            "placeholder":"Confirmer le nouveau de pass"
        })
    )