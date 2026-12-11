from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.models import Cart, CartItem
from catalog.models import Product
from .forms import OrderForm, OrderStatusFilterForm
from .models import Order, OrderItem
from .forms import OrderStatusForm
# Create your views here.
@login_required(login_url='login')
def order_view(request):
    # Récupère le panier associé au compte ou à la session courante.
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
    else:
        session_key = request.session.session_key
        cart = Cart.objects.filter(session_key=session_key).first() if session_key else None

    # Retourne au panier lorsqu'aucun panier non vide n'est disponible.
    if not cart:
        return redirect('cart:cart')

    cart_items = cart.items.select_related('product').prefetch_related('product__images')
    if not cart_items.exists():
        return redirect('cart:cart')

    # Prépare les sous-totaux et le total pour le récapitulatif.
    order_lines = []
    for cart_item in cart_items:
        order_lines.append({
            'item': cart_item,
            'subtotal': cart_item.product.price * cart_item.quantity,
        })

    order_total = sum(
        (line['subtotal'] for line in order_lines),
        Decimal('0.00'),
    )

    # Préremplit les coordonnées connues lorsque le client est connecté.
    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }

    # Valide les coordonnées envoyées ou préremplit le formulaire à l'affichage.
    if request.method == 'POST':
        form = OrderForm(request.POST)
        if form.is_valid():
            # Crée la commande et ses lignes sans laisser une commande partielle.
            with transaction.atomic():
                current_cart_items = list(
                    cart.items.select_for_update().select_related('product')
                )

                # Retourne au panier si celui-ci a été vidé avant la validation.
                if not current_cart_items:
                    return redirect('cart:cart')

                locked_products = []
                for cart_item in current_cart_items:
                    product = Product.objects.select_for_update().get(
                        pk=cart_item.product_id,
                    )

                    # Refuse la commande si un article n'est plus disponible en quantité suffisante.
                    if (
                        product.is_archived
                        or not product.is_available
                        or cart_item.quantity > product.quantity
                    ):
                        form.add_error(
                            None,
                            f'Le stock disponible pour "{product.name}" ne suffit plus.',
                        )
                        break

                    # Conserve le produit et son prix actuels pour créer la ligne de commande.
                    locked_products.append((cart_item, product))

                if not form.errors:
                    # Crée la commande en attente avec les coordonnées validées.
                    order = form.save(commit=False)
                    if request.user.is_authenticated:
                        order.user = request.user
                    else:
                        order.user = None
                    order.status = Order.Status.PENDING
                    order.save()

                    # Copie chaque article et son prix dans l'historique de commande.
                    OrderItem.objects.bulk_create([
                        OrderItem(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            quantity=cart_item.quantity,
                        )
                        for cart_item, product in locked_products
                    ])

                    # Vide uniquement les lignes qui viennent d'être commandées.
                    CartItem.objects.filter(
                        cart=cart,
                        pk__in=[cart_item.pk for cart_item, product in locked_products],
                    ).delete()

                    # Ajoute le message de succès uniquement après validation de la transaction.
                    order_reference = order.pk
                    transaction.on_commit(
                        lambda: messages.success(
                            request,
                            f'Votre commande a été enregistrée avec succès.',
                        )
                    )

                    # Redirige vers l'écran de confirmation de commande.
                    return redirect('order:order_confirmation', order_id=order.pk)
    else:
        form = OrderForm(initial=initial_data)

    # Affiche le formulaire et ses erreurs avec le récapitulatif.
    return render(request, 'order/order.html', {
        'form': form,
        'order_lines': order_lines,
        'order_total': order_total,
    })


@login_required(login_url='login')
def orders_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    status_filter_form = OrderStatusFilterForm(request.GET)
    status_filter_applied = False
    if status_filter_form.is_valid():
        status = status_filter_form.cleaned_data['status']
        if status:
            orders = orders.filter(status=status)
            status_filter_applied = True
    else:
        orders = orders.none()

    return render(request, 'order/order_history.html', {
        'orders': orders,
        'status_filter_form': status_filter_form,
        'status_filter_applied': status_filter_applied,
    })

from .order_function import get_detail_order, get_modify_status_order
@login_required(login_url='login')
def order_detail(request, order_id):

    template = 'order/order_detail.html'
    from_management_page_detail=False
    return get_detail_order(request, order_id, template, from_management_page_detail)

from management.views import staff_required
@staff_required
def modify_status_order(request, id):
    detail_order_page = 'order:order_detail'
    template = 'order/order_detail.html'
    from_management_page_detail = False
    return get_modify_status_order(
        request,
        id,
        detail_order_page,
        template,
        from_management_page_detail,
    )



@login_required(login_url='login')
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    order_items = order.items.select_related('product')
    return render(request, 'order/order_confirmation.html', {
        'order': order,
        'order_items': order_items,
        'order_total': order.total,
    })
