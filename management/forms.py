from django import forms

from catalog.models import Product, ProductImage, Category
# create your forms here

class ProductForm(forms.ModelForm):
    class Meta :
        model = Product
        fields = [
            'category',
            'image',
            'name',
            'description',
            'price',
            'quantity',
            'is_available',
            'is_archived',
        ]
        labels = {
            'category':'Catégorie du produit',
            'name':'Nom',
            'description':'Déscription',
            'price':'prix',
            'quantity':'Quantité',
            'is_available':'Disponibilité du produit',
            'is_archived':'Archiver le produit',
        }
        widgets = {
            "image": forms.FileInput()
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['name'].widget.attrs.update({
            "placeholder":"Nom du produit :"
        })

        self.fields['description'].widget.attrs.update({
            "placeholder":"Déscription du produit :"
        })

        self.fields['price'].widget.attrs.update({
            "placeholder":"Prix du produit :"
        })

        self.fields['quantity'].widget.attrs.update({
            "placeholder":"Quantité du produit :"
        })
        self.fields['image'].widget.attrs.update({
            "class":"product_main_image",

        })



    def clean_name(self):
        name = self.cleaned_data.get('name', '')
        if name :
            name = name.strip().title()
        else:
            raise forms.ValidationError("Le champ nom ne doit pas être vide")
        return name 

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get('is_archived'):
            cleaned_data['is_available'] = False
        return cleaned_data
    
    # def clean_description(self):
    #     description = self.cleaned_data.get('description', '')
    #     if description :
    #         description = description.strip()
    #         # description[0].upper()
    #     else:
    #         raise forms.ValidationError("Le champ description ne doit pas être vide")
    #     return description 

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True
class MultipleImageField(forms.ImageField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)
    def clean(self, data, initial = None):
        if not data:
            return []
        if not isinstance(data, (list, tuple)):
            data = [data]
        images_valides = []
        for file in data:
            image = super().clean(file, initial)
            images_valides.append(image)
        return images_valides
        # return super().clean(data, initial)

class ImagesSecondairesForm(forms.Form):
    images = MultipleImageField(
        widget = MultipleFileInput(
            attrs={
                "accept":"image/*",
                "multiple":True,
                "id":"images-secondaires",
                "class":"product_champ_secondaire_image",
            }
        ),
        required = False,
        label = ""
    )








# formulaire pour catégorie
class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name']
        labels={
            "name":"Nom"
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['name'].widget.attrs.update({
            "placeholder":"Entrez le nom de la catégorie :"
        })

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        name_exists = Category.objects.filter(name__iexact=name).exclude(pk=self.instance.pk).exists()
        if name_exists:
            raise forms.ValidationError("Ce nom de catégorie existe déja, essayez-en un autre.")    
        else:
            return name
            

class SalesFilterForm(forms.Form):
    date_from = forms.DateField(
        required=False,
        label='Du',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    date_to = forms.DateField(
        required=False,
        label='Au',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    search = forms.CharField(
        required=False,
        max_length=100,
        label='Rechercher',
        widget=forms.TextInput(attrs={
            'placeholder': 'Client, e-mail, téléphone ou référence',
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get('date_from')
        date_to = cleaned_data.get('date_to')
        if date_from and date_to and date_from > date_to:
            raise forms.ValidationError(
                'La date de début doit précéder ou être égale à la date de fin.',
            )
        return cleaned_data




        