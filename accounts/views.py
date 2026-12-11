from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from .forms import CreationUserForm, ConnectionUserForm
from django.contrib.auth.models import User

# Autorise l'acces uniquement aux visiteurs qui ne sont pas connectes.
def user_is_not_authenticated(user):
    return not user.is_authenticated

# Create your views here.
# fonction permettant de créer un utilisateur
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes
from django.urls import reverse 
from django.core.mail import send_mail
from django.core.mail import BadHeaderError
from smtplib import SMTPException
# Redirige vers l'accueil un utilisateur deja connecte.
@user_passes_test(
    user_is_not_authenticated,
    login_url='catalog:home',
    # N'ajoute pas ?next=... a l'URL de la page d'accueil.
    redirect_field_name=None,
)
def InscriptionForm(request):
    if request.method == "POST":
        form = CreationUserForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.is_active = False
            user.save()
            # encoder l'id de l'utilisateur 
            uid = urlsafe_base64_encode(force_bytes(user.id))
            token = default_token_generator.make_token(user)
            # construction du lien du verification de l'email
            lien_verification = request.build_absolute_uri(
                reverse(
                    'verification_email_user',
                    kwargs={
                        'uidb64':uid,
                        'token':token
                    }
                )
            )
            try:
                # Envoie le lien de verification a l'adresse email du compte.
                send_mail(
                    'Vérification de votre adresse email :',
                    (
                        "Bonjour,\n\n"
                        "Vous avez créé un compte sur notre boutique. "
                        "Cliquez sur le lien suivant pour vérifier votre adresse email et activer votre compte :\n\n"
                        f"{lien_verification}\n\n"
                        "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet email."
                    ),
                    None,
                    [user.email],
                )
            except (BadHeaderError, OSError, SMTPException):
                # Supprime le compte si le message ne peut pas etre envoye.
                user.delete()
                form.add_error(None, "L'email de vérification n'a pas pu être envoyé.")
            else:
                # Informe l'utilisateur que le message de verification est parti.
                return render(request, 'accounts/emailverification/email_verification_sent.html', {
                    'user': user,
                })
    else:
        form = CreationUserForm()
    return render(request, 'accounts/inscription.html', {
        "form":form,
    })
# fonction qui verifie le token et active par la suite le compte de l'utilisateur ?

def VerifyEmail(request, uidb64, token):
    try:
        # Decode l'identifiant de l'utilisateur contenu dans l'URL.
        uid = urlsafe_base64_decode(uidb64).decode()
        user = User.objects.get(id=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        # Affiche une erreur si l'utilisateur ou l'identifiant est invalide.
        return render(request, 'accounts/emailverification/invalid_token.html')

    # Vérifie que le token correspond bien à cet utilisateur.
    if default_token_generator.check_token(user, token):
        # Active le compte après vérification de l'adresse email.
        user.is_active = True
        user.save(update_fields=['is_active'])

        # Affiche la confirmation avant de proposer la connexion.
        return render(request, 'accounts/emailverification/email_verification_success.html')

    # Affiche une erreur si le token est invalide ou expiré.
    return render(request, 'accounts/emailverification/invalid_token.html')



# fonction permettant de connecter un user
# Importe la fonction Django qui verifie qu'une URL de redirection est autorisee.
from django.utils.http import url_has_allowed_host_and_scheme
# Redirige vers l'accueil un utilisateur deja connecte.
from cart.merge_card import merge_session_cart


@user_passes_test(
    user_is_not_authenticated,
    login_url='catalog:home',
    # N'ajoute pas ?next=... a l'URL de la page d'accueil.
    redirect_field_name=None,
)
def ConnectionForm(request):
    # Recupere next depuis le formulaire envoye ou depuis l'URL de la page de connexion.
    next_url = request.POST.get('next') or request.GET.get('next')

    if request.method == "POST":
        # Construit le formulaire avec les donnees saisies par l'utilisateur.
        form = ConnectionUserForm(request,data=request.POST)
        if form.is_valid():
            # Conserve la clé avant que la connexion puisse renouveler la session.
            session_key = request.session.session_key

            # Récupère l'utilisateur validé par le formulaire avant de le connecter.
            user = form.get_user()
            # Connecte l'utilisateur apres verification de son identifiant et de son mot de passe.
            login(request, user)
            # Fusionne le panier invité avec le panier permanent de l'utilisateur.
            merge_session_cart(user, session_key)
            # Verifie que next existe avant d'appeler la fonction de securite Django.
            if next_url and url_has_allowed_host_and_scheme(
                # URL demandee apres la connexion.
                next_url,
                # Autorise uniquement l'hote utilise par la requete actuelle.
                allowed_hosts={request.get_host()},
                # Exige HTTPS lorsque la requete actuelle utilise HTTPS.
                require_https=request.is_secure(),
            ):
                # Redirige vers la page demandee uniquement si elle est valide et sure.
                return redirect(next_url)
            # Utilise la page d'accueil comme destination par defaut.
            return redirect('catalog:home')
    else:
        # Affiche un formulaire vide lors de l'arrivee sur la page de connexion.
        form = ConnectionUserForm()
    # Renvoie la page de connexion avec le formulaire et la destination a conserver.
    return render(request, 'accounts/login.html',{
        'form':form,
        'next':next_url,
    })


# fonction qui permet de demander un email de rénitialisation de mots de pass
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth.forms import SetPasswordForm
def AskEmailResetPasswordForm(request):
    if request.method == 'POST':
        form = PasswordResetForm(data=request.POST)
        if form.is_valid():
            # Envoie le lien de reinitialisation a l'adresse email fournie.
            form.save(
                request=request,
                use_https=request.is_secure(),
                email_template_name='accounts/passwordforgot/password_reset_email.html',
                subject_template_name='accounts/passwordforgot/password_reset_subject.txt',
            )

            # Affiche une confirmation apres le traitement de la demande.
            return render(request, 'accounts/passwordforgot/password_reset_done.html')
    else:
        form = PasswordResetForm()
    return render(request, 'accounts/passwordforgot/AskEmailResetPassword.html', {
        'form':form,
    })
# ----------------------------
# fonction permettant de changer le mot de pass de l'utilisateur
from .forms import ChangePassWordForm
from django.contrib.auth import update_session_auth_hash
# Redirige les visiteurs non connectes vers la route de connexion nommee login.
@login_required(login_url='login')
def ChangePassWord(request):
    user = request.user
    if request.method == 'POST':
        form = ChangePassWordForm(user=user,data=request.POST)
        if form.is_valid():
            form.save()
            # Conserve la session active apres le changement du mot de passe.
            update_session_auth_hash(request, user)
            return redirect('catalog:home')
    else:
        form = ChangePassWordForm(user=user)
    return render(request, 'accounts/changepassword.html', {
        'form':form,
    })










# fonction qui permet de doconnecter un utilisateur connecté
@require_POST
def logout_view(request):
    logout(request)
    return redirect('catalog:home')