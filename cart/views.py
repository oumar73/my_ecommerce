from django.shortcuts import render, get_object_or_404, redirect
from catalog.models import Product
from .models import Cart, CartItem
from django.http import JsonResponse
# Create your views here.
def cart_view(request):
    if request.user.is_authenticated:
        cart, created_cart = Cart.objects.get_or_create(user=request.user)
    else:
        # on s'assure que la session est créée si elle n'existe pas encore
        if not request.session.session_key:
            request.session.create()
        # on récupère la session_key de la requête
        session_key = request.session.session_key
        # on récupère le panier correspondant à la session_key, ou on en crée un nouveau si aucun n'existe
        cart, created_cart = Cart.objects.get_or_create(session_key=session_key)

    cart_items = cart.items.select_related('product').prefetch_related('product__images')
    cart_lines = []

    # Calcule le sous-total de chaque produit pour l'affichage du panier.
    for cart_item in cart_items:
        cart_lines.append({
            'item': cart_item,
            'subtotal': cart_item.product.price * cart_item.quantity,
        })

    return render(request, 'cart/cart.html',{
        'cart_lines': cart_lines,
        'cart_item_count': cart_items.count(),
    })


def increase_cart_item(request, product_slug):
    if request.method == "POST":
        # Récupère le produit à partir de son slug.
        product = get_object_or_404(Product, slug=product_slug)

        # Récupère le panier de l'utilisateur connecté ou du visiteur.
        if request.user.is_authenticated:
            cart, created_cart = Cart.objects.get_or_create(user=request.user)
        else:
            # Crée une session avant de rechercher le panier du visiteur.
            if not request.session.session_key:
                request.session.create()
            session_key = request.session.session_key
            cart, created_cart = Cart.objects.get_or_create(session_key=session_key)

        # Récupère l'article correspondant au produit dans le panier actuel.
        cart_item = get_object_or_404(CartItem, cart=cart, product=product)
        maximum_quantity = min(10, product.quantity)

        # Retourne un JSON d'échec si l'utilisateur insiste au-delà des limites.
        if product.is_archived or not product.is_available or cart_item.quantity >= maximum_quantity:
            return JsonResponse({
                'success': False,
                'notification': f'La quantité de "{product.name}" ne peut pas augmenter.',
            })

        # Augmente la quantité lorsque le stock et la limite autorisent l'ajout.
        cart_item.quantity += 1
        cart_item.save(update_fields=['quantity'])
        # Retourne les informations mises à jour au format JSON.
        return JsonResponse({
            'success': True,
            'notification': f'La quantité de "{product.name}" a été mise à jour.',
            'quantity': cart_item.quantity,
            'subtotal': str(product.price * cart_item.quantity),
        })

    # Retourne un JSON d'erreur pour toute méthode différente de POST.
    return JsonResponse({
        'success': False,
        'notification': 'La méthode de la requête est invalide.',
    }, status=405)


def decrease_cart_item(request, product_slug):
    if request.method == "POST":
        # Récupère le produit à partir de son slug.
        product = get_object_or_404(Product, slug=product_slug)

        # Récupère le panier de l'utilisateur connecté ou du visiteur.
        if request.user.is_authenticated:
            cart, created_cart = Cart.objects.get_or_create(user=request.user)
        else:
            # Crée une session avant de rechercher le panier du visiteur.
            if not request.session.session_key:
                request.session.create()
            session_key = request.session.session_key
            cart, created_cart = Cart.objects.get_or_create(session_key=session_key)

        # Récupère l'article correspondant au produit dans le panier actuel.
        cart_item = get_object_or_404(CartItem, cart=cart, product=product)

        # Refuse de descendre sous une unité sans supprimer l'article.
        if cart_item.quantity <= 1:
            return JsonResponse({
                'success': False,
                'notification': f'La quantité de "{product.name}" ne peut pas être inférieure à 1.',
            })

        # Diminue la quantité de l'article du panier.
        cart_item.quantity -= 1
        cart_item.save(update_fields=['quantity'])
        # Retourne les informations mises à jour au format JSON.
        return JsonResponse({
            'success': True,
            'notification': f'La quantité de "{product.name}" a été mise à jour.',
            'quantity': cart_item.quantity,
            'subtotal': str(product.price * cart_item.quantity),
        })

    # Retourne un JSON d'erreur pour toute méthode différente de POST.
    return JsonResponse({
        'success': False,
        'notification': 'La méthode de la requête est invalide.',
    }, status=405)


def remove_cart_item(request, product_slug):
    if request.method == "POST":
        # Récupère le produit à partir de son slug.
        product = get_object_or_404(Product, slug=product_slug)

        # Récupère le panier de l'utilisateur connecté ou du visiteur.
        if request.user.is_authenticated:
            cart, created_cart = Cart.objects.get_or_create(user=request.user)
        else:
            # Crée une session avant de rechercher le panier du visiteur.
            if not request.session.session_key:
                request.session.create()
            session_key = request.session.session_key
            cart, created_cart = Cart.objects.get_or_create(session_key=session_key)

        # Récupère l'article correspondant au produit dans le panier actuel.
        cart_item = get_object_or_404(CartItem, cart=cart, product=product)

        # Supprime l'article sélectionné du panier.
        cart_item.delete()
        # Confirme la suppression au format JSON.
        return JsonResponse({
            'success': True,
            'notification': f'"{product.name}" a été supprimé du panier.',
        })

    # Retourne un JSON d'erreur pour toute méthode différente de POST.
    return JsonResponse({
        'success': False,
        'notification': 'La méthode de la requête est invalide.',
    }, status=405)

def add_to_cart(request, product_slug):
    if request.method == 'POST':
        # on récupère le produit demandé avant de créer ou modifier le panier
        product = get_object_or_404(Product, slug=product_slug)

        # on refuse l'ajout si le produit est désactivé ou sans stock
        if product.is_archived or not product.is_available or product.quantity <= 0:
            return JsonResponse({
                'success': False,
                'notification': f'Le produit "{product.name}" n’est pas disponible.',
            })

        # on vérifie que l'uitilisateur est connecté
        if request.user.is_authenticated:
            cart, created_cart = Cart.objects.get_or_create(user=request.user)
        else:
            # on s'assure que la session est créée si elle n'existe pas encore
            if not request.session.session_key:
                request.session.create()
            # on récupère la session_key de la requête
            session_key = request.session.session_key
            # on récupère le panier correspondant à la session_key, ou on en crée un nouveau si aucun n'existe
            cart, created_cart = Cart.objects.get_or_create(session_key=session_key)
        # on récupère l'élément du panier correspondant au produit, ou on en crée un nouveau si aucun n'existe
        cart_item, created_item = CartItem.objects.get_or_create(cart=cart, product=product)
        if not created_item:
            # si l'élément du panier existe déjà, on incrémente la quantité
            if cart_item.quantity >= product.quantity:
                return JsonResponse({'success': False, 'notification': f'La quantité du produit "{product.name}" ne peut pas dépasser {product.quantity}.'})
            else:
                if cart_item.quantity < 10:
                    cart_item.quantity += 1
                    cart_item.save()
                    return JsonResponse({'success': True, 'notification': f'La quantité du produit "{product.name}" a été mise à jour à {cart_item.quantity}.'})
                else:
                    return JsonResponse({'success': False, 'notification': f'La quantité du produit "{product.name}" ne peut pas dépasser 10.'})
        else:
            # Si l'élément vient d'être créé, confirmer l'ajout.
            return JsonResponse({'success': True, 'notification': f'Le produit "{product.name}" a été ajouté au panier.'})

    # Retourne un JSON d'erreur pour toute méthode différente de POST.
    return JsonResponse({
        'success': False,
        'notification': 'La méthode de la requête est invalide.',
    }, status=405)
            
            

            

        
        
        

