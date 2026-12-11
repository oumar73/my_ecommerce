from django.shortcuts import render, get_object_or_404
# Importe le module Django qui permet de personnaliser le chargement d'une relation liée.
from django.db.models import Prefetch
from .models import Category, Product, ProductImage
# Create your views here.
def home(request):
    categories = Category.objects.all()

    # Sélectionne les 10 produits les plus récents et précharge leurs images associées.
    products = Product.objects.filter(is_archived=False).order_by('-create_at')[:8]

    return render(request, 'catalog/home.html', {
        'categories':categories,
        'products':products,
    })

# fonction permettant de voir tous les produits
def all_products_view(request):
    # Sélectionne les images dans l'ordre de leur création pour placer la première en tête.
    ordered_images = ProductImage.objects.order_by('create_at')
    # Sélectionne les 10 produits les plus récents et précharge leurs images associées.
    products = Product.objects.filter(is_archived=False).order_by('-create_at').prefetch_related(
        # Personnalise le chargement de la relation inverse Product -> ProductImage.
        Prefetch(
            # Correspond à related_name='images' défini sur le modèle ProductImage.
            'images',
            # Utilise la requête triée afin que la première image soit accessible avec |first.
            queryset=ordered_images,
            # Enregistre les images dans product.ordered_images sans remplacer la relation images.
            to_attr='ordered_images',
        )
    )
    categories = Category.objects.all()
    return render(request, 'catalog/all_products.html', {
        'products':products,
        'categories':categories,
    })

# vue permettant d'afficher les details d'un produits
def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_archived=False)
    his_images = product.images.all()
    return render(request, 'catalog/product_detail.html', {
        'product':product,
        'images':his_images,
    })