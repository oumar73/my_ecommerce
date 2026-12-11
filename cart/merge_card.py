from django.db import transaction

from .models import Cart, CartItem


def merge_session_cart(user, session_key):
    # Arrête la fusion lorsqu'aucun panier invité n'est associé à la session.
    if not session_key:
        return

    # Récupère le panier invité créé avant la connexion.
    session_cart = Cart.objects.filter(session_key=session_key).first()
    if not session_cart:
        return

    # Fusionne les articles dans une seule opération de base de données.
    with transaction.atomic():
        user_cart, created_cart = Cart.objects.get_or_create(user=user)

        # Parcourt les articles du panier invité pour les transférer au compte.
        for session_item in session_cart.items.all():
            product = session_item.product

            # Ignore les produits devenus indisponibles ou sans stock.
            if not product.is_available or product.quantity <= 0:
                continue

            # Applique les mêmes limites que la vue add_to_cart.
            maximum_quantity = min(10, product.quantity)
            user_item, created_item = CartItem.objects.get_or_create(
                cart=user_cart,
                product=product,
            )

            if created_item:
                # Limite la quantité transférée lorsque le produit est nouveau.
                user_item.quantity = min(session_item.quantity, maximum_quantity)
            else:
                # Additionne les quantités sans dépasser les limites du panier.
                user_item.quantity = min(
                    user_item.quantity + session_item.quantity,
                    maximum_quantity,
                )

            user_item.save(update_fields=['quantity'])

        # Supprime le panier invité une fois sa fusion terminée.
        session_cart.delete()
