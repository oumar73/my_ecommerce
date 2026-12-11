from django.urls import path
from django.contrib.auth import views as auth_views
from . import views
urlpatterns=[
    path('', views.InscriptionForm, name="inscription"),
    path('login/', views.ConnectionForm, name="login"),
    path('logout/', views.logout_view, name="logout"),
    # l'utl permettant de changer le mot de pass
    path('ChangePassWord/', views.ChangePassWord, name="ChangePassWord"),
    # Verifie le token recu par email et active le compte de l'utilisateur.
    path(
        'verify-email/<uidb64>/<token>/',
        views.VerifyEmail,
        name='verification_email_user',
    ),

    # lien de la page qui demande à l'utilisateur son email au cas
    #  où il a oublié son mot de pass
    path('AskEmailResetPassword/', views.AskEmailResetPasswordForm, name='AskEmailResetPassword'),

    # Affiche le formulaire qui permet de choisir un nouveau mot de passe.
    path(
        'password-reset-confirm/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/passwordforgot/password_reset_confirm.html',
            success_url='/account/password-reset-complete/',
        ),
        name='password_reset_confirm',
    ),

    # Affiche la confirmation finale apres la modification du mot de passe.
    path(
        'password-reset-complete/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/passwordforgot/password_reset_complete.html',
        ),
        name='password_reset_complete',
    ),
    
]