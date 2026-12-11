const product_main_image = document.querySelector(".product_main_image");
const product_preview_image = document.querySelector(".product_preview_image");

// cliquer sur la div prévisualisation revient à cliquer sur le champ image pour chosisir l'image principale.
if (product_main_image && product_preview_image) {
    product_preview_image.addEventListener("click",()=>{
        product_main_image.click();
    })
    // prévisualisation de l'image principale
    product_main_image.addEventListener("change", ()=>{
        const file = product_main_image.files[0];
        if (file && file.type.startsWith('image/')){
            const url_file = URL.createObjectURL(file);
            const img = document.createElement('img');
            img.src = url_file;
            product_preview_image.replaceChildren(img);
        }
        else{
            product_preview_image.innerHTML = `<p>Chosissez une image principale.</p>`;
        }
    })
}

// code pour gérer les images secondaires du produit.



const div_nouvelles_image_secondaire=document.querySelector(".div_nouvelles_image_secondaire");
const btn_add_products_img_secondaires= document.querySelector(".btn_add_products_img_secondaires");
const product_champ_secondaire_image= document.querySelector(".product_champ_secondaire_image");
if (div_nouvelles_image_secondaire && btn_add_products_img_secondaires && product_champ_secondaire_image) {
    // cliquer sur le bouton ajouter des images secondaire, revient à cliquer sur le champ des img secondaires
    btn_add_products_img_secondaires.addEventListener("click", ()=>{
        product_champ_secondaire_image.click();
    })

    const datatransfert = new DataTransfer();
    product_champ_secondaire_image.addEventListener("change", ()=>{
        const files = Array.from( product_champ_secondaire_image.files);
        files.forEach(file =>{
            if(file && file.type.startsWith('image/')){
                datatransfert.items.add(file);
            }
            // on remplace le contenu de l'imput par notre liste cumulé
            // pour que django reçoive bien toutes les images à l'envoi
            product_champ_secondaire_image.files=datatransfert.files;
            // on met à jour l'affichage.
            afficherApercuSecondaire();
        })
    })


    function afficherApercuSecondaire(){
        // on vide la zone pour eviter les doublons
        div_nouvelles_image_secondaire.innerHTML = "";
        const files = Array.from(datatransfert.files);
        files.forEach((file, index) =>{
            // conteneur d'un apperçu d'image chosi (image + btn annuler)
            const wrapper = document.createElement("div");
            const img = document.createElement("img");
            img.src = URL.createObjectURL(file);
            // on libère l'url temporaire
            img.onload = ()=> URL.revokeObjectURL(img.src);
            const btn = document.createElement('button');
            btn.type = "button";
            btn.textContent = "Annuler";

            btn.addEventListener("click",()=>{
                datatransfert.items.remove(index);
                product_champ_secondaire_image.files = datatransfert.files;
                afficherApercuSecondaire();
            })
            wrapper.append(img, btn);
            div_nouvelles_image_secondaire.appendChild(wrapper);
        })
    }
}
const btns_product_delete_imgs = document.querySelectorAll(".btn_product_delete_img");
btns_product_delete_imgs.forEach(btn =>{
    let input_hidden = null;
    const img = btn.parentElement.querySelector('img');
    
    btn.addEventListener("click",()=>{
        

        if (!input_hidden){
            input_hidden = document.createElement('input');
            input_hidden.type = "hidden";
            input_hidden.name = "id_img_delete";
            input_hidden.value = btn.dataset.id_img;
          
            const form = btn.closest('form');
            form.appendChild(input_hidden);
            img.style.opacity = '0.7';

            btn.textContent = "Annuler"
        }else{
            input_hidden.remove();
            input_hidden=null;
            btn.textContent = "Supprimer";
            img.style.opacity = "1";
        }        

    })
    
    
})