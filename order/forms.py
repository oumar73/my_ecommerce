from django import forms
from .models import Order   


class OrderForm(forms.ModelForm):
	# Configure les champs de coordonnées visibles au moment de la commande.
	class Meta:
		model = Order
		fields = [
			'last_name',
			'first_name',
			'email',
			'phone',
			'address',
			'quartier',
			'city',
		]
		labels = {
			'first_name': 'Prénom',
			'last_name': 'Nom',
			'email': 'Adresse e-mail',
			'phone': 'Téléphone',
			'address': 'Adresse',
			'quartier': 'Quartier',
			'city': 'Ville',
		}
		# Donne un exemple de saisie dans chaque champ du formulaire.
		widgets = {
			'first_name': forms.TextInput(attrs={'placeholder': 'Entrez votre prénom'}),
			'last_name': forms.TextInput(attrs={'placeholder': 'Entrez votre nom'}),
			'email': forms.EmailInput(attrs={'placeholder': 'exemple@email.com'}),
			'phone': forms.TextInput(attrs={'placeholder': '+224 600 00 00 00'}),
			'address': forms.TextInput(attrs={'placeholder': 'Rue, secteur ou repère'}),
			'quartier': forms.TextInput(attrs={'placeholder': 'Entrez votre quartier'}),
			'city': forms.TextInput(attrs={'placeholder': 'Exemple : Conakry'}),
		}

class OrderStatusForm(forms.ModelForm):
	class Meta:
		model = Order
		fields = ['status']

class OrderStatusFilterForm(forms.Form):
	status = forms.ChoiceField(
		choices=[('', 'Tous les statuts'), *Order.Status.choices],
		required=False,
		label='Filtrer par statut',
	)
