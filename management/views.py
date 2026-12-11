from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect, render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db.models import DecimalField, Exists, F, OuterRef, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.db import transaction
from decimal import Decimal
from django.db.models.deletion import ProtectedError
from order.models import Order
from order.models import OrderItem
from cart.models import CartItem
from catalog.models import Product, ProductImage, Category
from django.db.models import Prefetch
from django.contrib import messages

# Create your views here.
from functools import wraps
from django.contrib import messages
# permet de vérifier qu'un utilisateur est non seulement connecté, mais aussi fait partir du staff
def staff_required(wiew_function):
    @wraps(wiew_function)
    @login_required(login_url='login')
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, "Accès interdit : vous n'avez pas l'autorisation")
            return redirect('catalog:home')
        return wiew_function(request, *args, **kwargs)
    return wrapper
#fonction permettant de vérifier l'admin
def is_admin(request):
    return request.user.is_superuser  




@staff_required
def management(request):
    delivered_orders = Order.objects.filter(status=Order.Status.DELIVERED)
    delivered_revenue = delivered_orders.aggregate(
        total=Coalesce(
            Sum(F('items__unit_price') * F('items__quantity')),
            Value(Decimal('0.00')),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    )['total']

    return render(request, 'management/dashboard.html', {
        'product_count': Product.objects.filter(is_archived=False).count(),
        'archived_product_count': Product.objects.filter(is_archived=True).count(),
        'category_count': Category.objects.count(),
        'order_count': Order.objects.count(),
        'pending_order_count': Order.objects.filter(
            status=Order.Status.PENDING,
        ).count(),
        'delivered_order_count': delivered_orders.count(),
        'delivered_revenue': delivered_revenue,
    })
# permet de lister les produits dans l'espace administrateur
@staff_required
def management_product_list(request):
    order_history = OrderItem.objects.filter(product_id=OuterRef('pk'))
    products = Product.objects.annotate(
        has_order_history=Exists(order_history),
    ).order_by('-create_at')
    # créer les pages de 10 produits 
    paginator = Paginator(products, 8)
    # Recuperer le numéro de page
    num_page = request.GET.get('page', 1)
    # Séléctionner les produits de cette page
    produits_page = paginator.get_page(num_page)
    # selectionner les catégories
    categories = Category.objects.all()
    return render(request, 'management/management_products.html',{
        'products':produits_page,
        'num_page':num_page,
        'categories':categories,
        'staff_manager':True
    })

# permettre à l'administrateur d'ajouter un produit
from .forms import ProductForm
from .forms import ImagesSecondairesForm
from catalog.models import ProductImage
@staff_required
def add_product(request):
    if is_admin(request):
        if request.method == "POST":   
                form_product = ProductForm(request.POST, request.FILES)
                form_images = ImagesSecondairesForm(request.POST, request.FILES)
                if form_product.is_valid() and form_images.is_valid():
                    with transaction.atomic():
                        # enregistrer le produit et son image principale
                        product = form_product.save()
                        # récuper les images sécondaires
                        images_secondaires = form_images.cleaned_data["images"]
                        for img in images_secondaires:
                            # enregistrer chaque image secondaire
                            ProductImage.objects.create(
                                product = product,
                                image = img
                            )
                    messages.success(request,"Produit ajouté avec succès.")
                    return redirect('management:management_product_list') 
        else:
            form_product = ProductForm()
            form_images = ImagesSecondairesForm(request.POST, request.FILES)
        return render(request,"management/add_product.html",{
            'form':form_product,
            'form_images':form_images,
        })
    else:
        messages.error(request, "Vous n'êtes pas autorisé à ajouter un produit")
        return redirect('management:management_product_list')
# permet à un administrateur de modifier un produit
@staff_required
def modify_product(request, slug):
    if is_admin(request):
        product = get_object_or_404(Product, slug= slug)
        img_product = product.images.all()
        if request.method == "POST":
            form = ProductForm(request.POST, request.FILES, instance=product)
            form_images = ImagesSecondairesForm(request.POST, request.FILES)
            if form.is_valid() and form_images.is_valid():
                with transaction.atomic():
                    form.save()
                    if product.is_archived:
                        CartItem.objects.filter(product=product).delete()
                    # recuperer les id des images à supprimer
                    id_imgs_to_delete = request.POST.getlist('id_img_delete')
                    id_imgs_to_delete = [i for i in id_imgs_to_delete if i.isdigit()]
                    # suppression des images dans le disque et dans la base de donné.

                    ProductImage.objects.filter(id__in = id_imgs_to_delete, product=product).delete()
                    # recuperer les images à ajouter
                    new_imgs = form_images.cleaned_data["images"]
                    for img in new_imgs:
                        ProductImage.objects.create(
                            product=product,
                            image = img
                        )
                messages.success(request,"Produit modifier avec succès")
                return redirect('management:management_product_list')
        else:
            form = ProductForm(instance=product)
            form_images = ImagesSecondairesForm()
        return render(request,"management/add_product.html",{
            'product':product,
            "form_images":form_images,
            'form':form,
            'img_product':img_product,
        })
    
    else:
        messages.error(request, "Vous n'êtes pas autorisé à modifier un produit")
        return redirect('management:management_product_list')

# permet à un administrateur de supprimer un produit
@staff_required
def del_product(request):
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'notification': 'La suppression doit être envoyée avec la méthode POST.',
        }, status=405)

    if not is_admin(request):
        return JsonResponse({
            'success': False,
            'notification': "Vous n'êtes pas autorisé à supprimer un produit.",
        }, status=403)

    slug = request.POST.get('slug', '').strip()
    if not slug:
        return JsonResponse({
            'success': False,
            'notification': 'Le produit à supprimer est introuvable.',
        }, status=400)

    product = Product.objects.filter(slug=slug).first()
    if product is None:
        return JsonResponse({
            'success': False,
            'notification': 'Ce produit n’existe plus.',
        }, status=404)

    product_name = product.name
    with transaction.atomic():
        if OrderItem.objects.filter(product=product).exists():
            product.is_archived = True
            product.is_available = False
            product.save()
            CartItem.objects.filter(product=product).delete()
            return JsonResponse({
                'success': True,
                'archived': True,
                'notification': (
                    f'Le produit « {product_name} » a été archivé car il figure '
                    'dans l’historique des commandes.'
                ),
            })

        product.delete()

    return JsonResponse({
        'success': True,
        'archived': False,
        'notification': f'Le produit « {product_name} » a été supprimé.',
    })

# fonction permettant de lister les catégories dans l'espace administrateurs
@staff_required
def management_category_list(request):
    categorys = Category.objects.order_by('-create_at')
    return render(request, 'management/management_categorys.html',{
        "categorys":categorys,
    })


@staff_required
def del_category(request):
    if request.method != 'POST':
        return JsonResponse({
            'success': False,
            'notification': 'La suppression doit être envoyée avec la méthode POST.',
        }, status=405)

    if not is_admin(request):
        return JsonResponse({
            'success': False,
            'notification': "Vous n'êtes pas autorisé à supprimer une catégorie.",
        }, status=403)

    slug = request.POST.get('slug', '').strip()
    if not slug:
        return JsonResponse({
            'success': False,
            'notification': 'La catégorie à supprimer est introuvable.',
        }, status=400)

    category = get_object_or_404(Category, slug=slug)
    category_name = category.name
    try:
        category.delete()
    except ProtectedError:
        return JsonResponse({
            'success': False,
            'notification': (
                f'Impossible de supprimer « {category_name} » car des produits '
                'sont encore associés à cette catégorie.'
            ),
        }, status=409)

    return JsonResponse({
        'success': True,
        'notification': f'La catégorie « {category_name} » a été supprimée.',
    })


from .forms import CategoryForm
@staff_required
def add_category(request):
    if is_admin(request):
        if request.method == "POST":

            form = CategoryForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request,"Catégorie ajouté avec succès")
                return redirect('management:management_category_list')
        else:
            form = CategoryForm()
            
        return render(request, 'management/add_category.html',{
            'form':form
        })
    else:
        messages.error(request, "Vous n'avez pas l'autorisation d'ajouter une catégorie")
        return redirect('management:management_category_list')

@staff_required
def modify_category(request, slug):
    if is_admin(request):
        category = get_object_or_404(Category, slug=slug)
        if request.method == "POST":
            form = CategoryForm(request.POST, instance = category)
            if form.is_valid():
                form.save()
                messages.success(request,"Catégorie modifié avec succès")
                return redirect('management:management_category_list')
        else:
            form = CategoryForm(instance = category)
            return render(request, 'management/add_category.html', {
                'form':form,
                'category':category,
            })
    else:
        messages.error(request, "Vous n'avez pas l'autorisation de modifier une catégorie")
        return redirect('management:management_category_list')

from order.forms import OrderStatusFilterForm, OrderStatusForm
from .forms import SalesFilterForm


@staff_required
def management_order_list(request):
    orders = Order.objects.all()
    status_filter_form = OrderStatusFilterForm(request.GET)
    status_filter_applied = False
    if status_filter_form.is_valid():
        status = status_filter_form.cleaned_data['status']
        if status:
            orders = orders.filter(status=status)
            status_filter_applied = True
    else:
        orders = orders.none()

    is_staff = request.user.is_staff
    return render(request, 'management/management_order_list.html', {
        'orders':orders,
        'is_staff':is_staff,
        'status_filter_form': status_filter_form,
        'status_filter_applied': status_filter_applied,
    })


@staff_required
def management_sales(request):
    orders = Order.objects.filter(status=Order.Status.DELIVERED)
    sales_filter_form = SalesFilterForm(request.GET)
    if sales_filter_form.is_valid():
        date_from = sales_filter_form.cleaned_data['date_from']
        date_to = sales_filter_form.cleaned_data['date_to']
        search = sales_filter_form.cleaned_data['search'].strip()

        if date_from:
            orders = orders.filter(delivered_at__date__gte=date_from)
        if date_to:
            orders = orders.filter(delivered_at__date__lte=date_to)
        if search:
            search_query = (
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(phone__icontains=search)
            )
            if search.isdecimal():
                search_query |= Q(pk=int(search))
            orders = orders.filter(search_query)
    else:
        orders = orders.none()

    revenue = orders.aggregate(
        total=Coalesce(
            Sum(F('items__unit_price') * F('items__quantity')),
            Value(Decimal('0.00')),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    )['total']
    orders = orders.annotate(
        sales_total=Coalesce(
            Sum(F('items__unit_price') * F('items__quantity')),
            Value(Decimal('0.00')),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    ).order_by('-delivered_at', '-created_at')
    paginator = Paginator(orders, 10)
    page_obj = paginator.get_page(request.GET.get('page'))

    pagination_query = request.GET.copy()
    pagination_query.pop('page', None)
    sales_filter_applied = any(
        request.GET.get(field)
        for field in ('date_from', 'date_to', 'search')
    )
    return render(request, 'management/management_sales.html', {
        'orders': page_obj.object_list,
        'revenue': revenue,
        'sales_filter_form': sales_filter_form,
        'page_obj': page_obj,
        'pagination_query': pagination_query.urlencode(),
        'sales_filter_applied': sales_filter_applied,
    })


from order.order_function import get_detail_order, get_modify_status_order
@staff_required
def management_order_detail(request, order_id):

    template = 'management/management_order_detail.html'
    from_management_page_detail = True
    return get_detail_order(request, order_id, template, from_management_page_detail)

@staff_required
def modify_status_order(request, order_id):
    detail_order_page = 'management:management_order_detail'
    template = 'management/management_order_detail.html'
    from_management_page_detail = True
    return get_modify_status_order(
        request,
        order_id,
        detail_order_page,
        template,
        from_management_page_detail,
    )