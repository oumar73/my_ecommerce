from django.shortcuts import get_object_or_404, render, redirect
from order.models import Order
from order.forms import OrderStatusForm
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from catalog.models import Product


def is_status_transition_allowed(current_status, new_status):
    """Vérifie si le passage d'un statut de commande à un autre est autorisé."""
    allowed_transitions = {
        Order.Status.PENDING: {
            Order.Status.CONFIRMED,
            Order.Status.CANCELLED,
        },
        Order.Status.CONFIRMED: {
            Order.Status.DELIVERED,
            Order.Status.CANCELLED,
        },
        Order.Status.DELIVERED: set(),
        Order.Status.CANCELLED: {
            Order.Status.PENDING,
        },
    }
    return (
        current_status == new_status
        or new_status in allowed_transitions.get(current_status, set())
    )


def confirm_order_stock(order, form):
    """Vérifie toutes les lignes puis déduit le stock de la commande."""
    quantities = {}
    product_names = {}

    for item in order.items.all():
        if item.product_id is None:
            form.add_error(
                None,
                f'Le produit « {item.product_name} » n’existe plus dans le catalogue.',
            )
            return False

        quantities[item.product_id] = (
            quantities.get(item.product_id, 0) + item.quantity
        )
        product_names[item.product_id] = item.product_name

    if not quantities:
        form.add_error(None, 'Cette commande ne contient aucun article.')
        return False

    products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=sorted(quantities))
        .order_by('pk')
    }

    # Vérifie tous les stocks avant d'en diminuer un seul.
    for product_id, quantity in quantities.items():
        product = products.get(product_id)
        if (
            product is None
            or (not product.is_available and not product.is_archived)
            or product.quantity < quantity
        ):
            form.add_error(
                None,
                f'Le stock disponible pour « {product_names[product_id]} » '
                'ne suffit plus.',
            )
            return False

    # Déduit le stock seulement après la validation de chaque produit.
    for product_id, quantity in quantities.items():
        product = products[product_id]
        product.quantity -= quantity
        product.save(update_fields=['quantity'])

    return True


def restore_cancelled_order_stock(order):
    """Restitue le stock des produits existants d'une commande annulée."""
    quantities = {}
    missing_products = []

    for item in order.items.all():
        if item.product_id is None:
            missing_products.append(item.product_name)
            continue

        quantities[item.product_id] = (
            quantities.get(item.product_id, 0) + item.quantity
        )

    products = {
        product.pk: product
        for product in Product.objects.select_for_update()
        .filter(pk__in=sorted(quantities))
        .order_by('pk')
    }

    # Conserve l'annulation mais signale les produits supprimés du catalogue.
    missing_product_ids = set(quantities) - set(products)
    missing_products.extend(
        item.product_name
        for item in order.items.all()
        if item.product_id in missing_product_ids
    )

    for product_id, quantity in quantities.items():
        product = products.get(product_id)
        if product is not None:
            product.quantity += quantity
            product.save(update_fields=['quantity'])

    return missing_products


def get_detail_order(request, order_id, template, from_management_page_detail):
    if from_management_page_detail:
        # Le décorateur de la vue management autorise déjà uniquement le staff.
        order = get_object_or_404(Order, pk=order_id)
    else:
        # Un client ne peut consulter que ses propres commandes.
        order = get_object_or_404(
            Order,
            pk=order_id,
            user=request.user,
        )
    order_items = order.items.select_related('product')
    form = OrderStatusForm(instance=order)
    return render(request, template, {
        'order': order,
        'order_items': order_items,
        'order_total': order.total,
        'form':form,
        'is_staff':request.user.is_staff,
        'from_management_page_detail':from_management_page_detail,
    })


def get_modify_status_order(
    request,
    id,
    detail_order_page,
    template,
    from_management_page_detail,
):
    order = get_object_or_404(Order, id = id)
    if request.method == 'POST':
        if not request.user.is_superuser:
            messages.error(request, "Vous n'êtes pas autorisé à modifier le status d'une commende")
            return redirect(detail_order_page, order_id = id)

        # Regroupe le verrouillage, la mise à jour du stock et du statut.
        with transaction.atomic():
            order = get_object_or_404(
                Order.objects.select_for_update(),
                id=id,
            )
            # Garde le statut enregistré avant que le formulaire ne modifie l'instance.
            current_status = order.status
            form = OrderStatusForm(request.POST, instance=order)

            if form.is_valid():
                new_status = form.cleaned_data['status']

                if not is_status_transition_allowed(current_status, new_status):
                    form.add_error(
                        'status',
                        "Cette transition de statut n'est pas autorisée.",
                    )
                else:
                    stock_updated = True

                    # Déduit le stock seulement lors de la première confirmation.
                    if (
                        new_status == Order.Status.CONFIRMED
                        and current_status != Order.Status.CONFIRMED
                    ):
                        if order.stock_deducted:
                            form.add_error(
                                'status',
                                "Le stock de cette commande a déjà été déduit.",
                            )
                            stock_updated = False
                        else:
                            stock_updated = confirm_order_stock(order, form)
                            if stock_updated:
                                order.stock_deducted = True

                    # Restitue le stock uniquement avant l'expédition.
                    elif (
                        new_status == Order.Status.CANCELLED
                        and current_status == Order.Status.CONFIRMED
                        and order.stock_deducted
                    ):
                        missing_products = restore_cancelled_order_stock(order)
                        order.stock_deducted = False
                        if missing_products:
                            messages.warning(
                                request,
                                'Stock non restitué pour les produits supprimés : '
                                + ', '.join(sorted(set(missing_products))),
                            )

                    if (
                        new_status == Order.Status.DELIVERED
                        and current_status != Order.Status.DELIVERED
                    ):
                        order.delivered_at = timezone.now()

                    if stock_updated and not form.errors:
                        form.save()
                        messages.success(
                            request,
                            'Statut de la commande modifié avec succès.',
                        )
                        return redirect(detail_order_page, order_id=id)
            # Le ModelForm peut déjà avoir changé l'instance même sans sauvegarde.
            order.status = current_status
    else:
        form = OrderStatusForm(instance=order)

    # Prépare les articles pour réafficher le détail avec le formulaire soumis.
    order_items = order.items.select_related('product')

    # Conserve le formulaire invalide afin que Django rende ses erreurs dans la page.
    return render(request, template, {
        'order': order,
        'order_items': order_items,
        'order_total': order.total,
        'form': form,
        'is_staff': request.user.is_staff,
        'from_management_page_detail': from_management_page_detail,
    })
