from django.db import models
from django.utils.text import slugify
import uuid
# Create your models here.
# création des models category et product pour gérer le catalog

# Construit un slug avec le nom et un identifiant deja disponible avant la sauvegarde.
def generate_slug(name, unique_id):
    # Transforme le nom en texte lisible et compatible avec une URL.
    name_slug = slugify(name) or 'element'

    # Ajoute l'identifiant unique pour eviter les doublons sans seconde sauvegarde.
    return f'{name_slug}-{unique_id}'


class Category(models.Model):
    # Genere un identifiant unique avant la creation de la categorie.
    unique_category_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=255, unique=True, editable=False)
    create_at = models.DateTimeField(auto_now_add=True)

    # Regener le slug a chaque sauvegarde, notamment apres un changement de nom.
    def save(self, *args, **kwargs):
        self.slug = generate_slug(self.name, self.unique_category_id)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name}"

class Product(models.Model):
    # Genere un identifiant unique avant la creation du produit.
    unique_product_id = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    image = models.ImageField(upload_to='products_img_main/')
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=255, unique=True, editable=False)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=None)
    is_available = models.BooleanField(default=True)
    is_archived = models.BooleanField(default=False)
    create_at = models.DateTimeField(auto_now_add=True)
    update_at = models.DateTimeField(auto_now=True)

    # Regener le slug a chaque sauvegarde, notamment apres un changement de nom.
    def save(self, *args, **kwargs):
        self.slug = generate_slug(self.name, self.unique_product_id)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} de la catégorie : {self.category.name}"

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='products/')

    create_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"image de {self.product.name}"

# supprimer un produit signifie le supprimer automatiquement du dossier media
from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver
from django.db import transaction


@receiver(post_delete, sender=Product)
def delete_image_main_file(sender, instance, **kwargs):
    if instance.image:
        storage , name = instance.image.storage, instance.image.name
        transaction.on_commit(lambda: storage.delete(name))
        # instance.image.delete(save=False)


@receiver(post_delete, sender=ProductImage)
def delete_image_seconds_file(sender, instance, **kwargs):
    if instance.image:
        storage , name = instance.image.storage, instance.image.name
        transaction.on_commit(lambda: storage.delete(name))
        # instance.image.delete(save=False)

@receiver(pre_save, sender=Product)
def delete_old_main_image(sender, instance, **kwargs):
    if not instance.pk:
        return
    try:
        old = Product.objects.get(pk=instance.pk)
    except Product.DoesNotExist:
        return
    # 
    if old.image and old.image != instance.image:
        storage , name = old.image.storage, old.image.name
        transaction.on_commit(lambda: storage.delete(name))