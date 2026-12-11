from decimal import Decimal

from django.conf import settings
from django.db import models

from catalog.models import Product


class Order(models.Model):
	# Définit les étapes possibles du traitement d'une commande.
	class Status(models.TextChoices):
		PENDING = 'pending', 'En attente'
		CONFIRMED = 'confirmed', 'Confirmée'
		DELIVERED = 'delivered', 'Livrée'
		CANCELLED = 'cancelled', 'Annulée'

	# L'utilisateur est facultatif pour permettre les commandes invitées plus tard.
	user = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='orders',
	)

	# Conserve les coordonnées fournies au moment de la commande.
	first_name = models.CharField(max_length=100)
	last_name = models.CharField(max_length=100)
	email = models.EmailField()
	phone = models.CharField(max_length=30)
	address = models.CharField(max_length=255)
	city = models.CharField(max_length=100)
	quartier = models.CharField(max_length=100)
	

	# Enregistre l'état et les dates de suivi de la commande.
	status = models.CharField(
		max_length=20,
		choices=Status.choices,
		default=Status.PENDING,
	)
	# Indique si les quantités de cette commande ont été retirées du stock.
	stock_deducted = models.BooleanField(default=False)
	# Enregistre le moment où la commande passe au statut livrée.
	delivered_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)


	@property
	def total(self):
		# Calcule le montant de la commande à partir de ses lignes.
		return sum(
			(item.unit_price * item.quantity for item in self.items.all()),
			Decimal('0.00'),
		)

	def __str__(self):
		# Identifie la commande sans dépendre de la présence d'un utilisateur.
		return f'Commande #{self.pk}, status : {self.status}, client : {self.first_name} {self.last_name}'


class OrderItem(models.Model):
	# Relie cette ligne à la commande correspondante.
	order = models.ForeignKey(
		Order,
		on_delete=models.CASCADE,
		related_name='items',
	)

	# Conserve le lien vers le produit sans effacer l'historique s'il est supprimé.
	product = models.ForeignKey(
		Product,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='order_items',
	)

	# Copie le nom et le prix tels qu'ils étaient au moment de la commande.
	product_name = models.CharField(max_length=100)
	unit_price = models.DecimalField(max_digits=10, decimal_places=2)
	quantity = models.PositiveIntegerField(default=1)

	@property
	def subtotal(self):
		# Calcule le sous-total de cette ligne de commande.
		return self.unit_price * self.quantity

	def __str__(self):
		# Affiche le nom et la quantité du produit commandé.
		return f'{self.quantity} x {self.product_name}'
