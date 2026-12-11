from decimal import Decimal, InvalidOperation

from django.db.models import Exists, OuterRef, Prefetch
from django.http import JsonResponse
from django.shortcuts import render
from django.template.loader import render_to_string

from catalog.models import Category, Product, ProductImage
from order.models import OrderItem


# Retourne les cartes produits filtrees au format JSON pour le JavaScript.
def search_products(request):
	query = request.GET.get('q', '').strip()
	category_slug = request.GET.get('category', '').strip()
	min_price = request.GET.get('min_price', '').strip()
	max_price = request.GET.get('max_price', '').strip()
	sort = request.GET.get('sort', '').strip()
	archived_filter = request.GET.get('is_archived', '').strip()
	staff_manager = (
		request.GET.get('staff_manager', '').strip()
		and request.user.is_authenticated
		and request.user.is_staff
	)

	products = Product.objects.order_by('create_at')
	if staff_manager:
		order_history = OrderItem.objects.filter(product_id=OuterRef('pk'))
		products = products.annotate(
			has_order_history=Exists(order_history),
		)
	if not staff_manager:
		products = products.filter(is_archived=False)

	# Applique la recherche sur le nom sans distinguer les majuscules et minuscules.
	if query:
		products = products.filter(name__icontains=query)

	# Applique le filtre de categorie selectionne dans le formulaire.
	if category_slug:
		products = products.filter(category__slug=category_slug)

	# Le filtre d'archivage est reserve aux pages de gestion.
	if staff_manager and archived_filter in {'yes', 'no'}:
		products = products.filter(
			is_archived=(archived_filter == 'yes'),
		)

	# Convertit les bornes de prix valides avant de les appliquer a la requete.
	try:
		if min_price:
			products = products.filter(price__gte=Decimal(min_price))
		if max_price:
			products = products.filter(price__lte=Decimal(max_price))
	except InvalidOperation:
		products = Product.objects.none()

	# Applique le tri demande ou conserve l'ordre des produits recents.
	if sort == 'price_asc':
		products = products.order_by('price', '-create_at')
	elif sort == 'price_desc':
		products = products.order_by('-price', '-create_at')
	else:
		products = products.order_by('-create_at')

	# Limite la reponse AJAX aux 40 premiers produits selon le tri choisi.
	products = products[:40]
	if staff_manager:
		product_cards = ''.join(
			render_to_string(
				'management/partial/card_product.html',
				{'product':product},
				request=request
			)
			for product in products
		)
	else:
		# Reutilise la carte existante pour la version HTML et pour la reponse JSON.
		product_cards = ''.join(
			render_to_string(
				'catalog/partial/card_product.html',
				{'product': product},
				request=request,
			)
			for product in products
		)

	# Une requete AJAX attend un JSON exploitable par JavaScript.
	if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
		# if staff_manager:

		return JsonResponse({
			'html': product_cards,
		})

	# Une navigation normale doit afficher la page HTML complete pour l'utilisateur.
	categories = Category.objects.all()
	context = {
			'products': products,
			'categories': categories,
			'staff_manager': staff_manager,
		}
	if staff_manager:
		return render(request, 'management/management_products.html',context)
	else:
		return render(request,'catalog/all_products.html',context)
