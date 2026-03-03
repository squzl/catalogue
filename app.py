import os
import random
import re
import tempfile
import io
import pytesseract
from PIL import Image
import streamlit as st
from openpyxl import Workbook, load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.utils import get_column_letter
from openpyxl.styles import Alignment, Border, Side

# Configuration de la page Web
st.set_page_config(page_title="Générateur de Catalogue", page_icon="📝")
st.title("Générateur & Mise à jour de Catalogue OCR ☁️")

COULEURS_ATTENDUES = [
    "black", "white", "blue", "gold", "silver", "allblack", "taupe", 
    "camel", "fushia", "green", "yellow", "brown", "pink", "red", 
    "navy", "champagne", "apricot", "beige", "nude", "khaki", 
    "orange", "purple", "wine", "coffee"
]

# === INTERFACE WEB ===
st.markdown("### 1. (Optionnel) Catalogue existant")
fichier_excel_upload = st.file_uploader("Uploadez un catalogue à mettre à jour (.xlsx)", type=["xlsx"])

st.markdown("### 2. Images à analyser")
fichiers_images_upload = st.file_uploader("Sélectionnez vos images", type=["png", "jpg", "jpeg"], accept_multiple_files=True)

if st.button("✅ 3. Générer le catalogue", type="primary"):
    if not fichiers_images_upload:
        st.warning("⚠️ Veuillez uploader au moins une image.")
    else:
        with st.spinner("Analyse des images et génération de l'Excel en cours..."):
            
            # Création d'un dossier temporaire caché pour stocker les images pendant le traitement
            with tempfile.TemporaryDirectory() as tmpdir:
                references_existantes = set()
                
                # Styles Excel
                center_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                thin_border = Border(
                    left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin')
                )

                # Chargement ou création de l'Excel
                if fichier_excel_upload is not None:
                    wb = load_workbook(fichier_excel_upload)
                    ws = wb.active
                    for row in range(2, ws.max_row + 1):
                        val = ws.cell(row=row, column=2).value
                        if val:
                            references_existantes.add(str(val).strip())
                else:
                    wb = Workbook()
                    ws = wb.active
                    ws.title = "Catalogue"
                    ws.append(["Image", "Référence", "Coloris", "Prix (€)"])
                    ws.column_dimensions[get_column_letter(1)].width = 44.3
                    ws.column_dimensions[get_column_letter(2)].width = 15
                    ws.column_dimensions[get_column_letter(3)].width = 20
                    ws.column_dimensions[get_column_letter(4)].width = 15
                    for col in range(1, 5):
                        cell = ws.cell(row=1, column=col)
                        cell.alignment = center_alignment
                        cell.border = thin_border

                images_ajoutees = 0

                # Traitement des images
                for img_upload in fichiers_images_upload:
                    ref = os.path.splitext(img_upload.name)[0]

                    if ref in references_existantes:
                        continue 

                    # Sauvegarde temporaire de l'image pour qu'Openpyxl puisse la lire
                    tmp_img_path = os.path.join(tmpdir, img_upload.name)
                    with open(tmp_img_path, "wb") as f:
                        f.write(img_upload.getbuffer())

                    # OCR
                    image = Image.open(tmp_img_path)
                    ocr_result = pytesseract.image_to_string(image, lang='eng').lower()
                    
                    color_list = []
                    for couleur in COULEURS_ATTENDUES:
                        if re.search(r'\b' + couleur + r'\b', ocr_result):
                            color_list.append(couleur.upper())
                            
                    if "ALLBLACK" in color_list and "BLACK" in color_list:
                        color_list.remove("BLACK")

                    # Insertion Excel
                    excel_img = ExcelImage(tmp_img_path)
                    excel_img.width = 226
                    excel_img.height = 302

                    start_row = ws.max_row + 1
                    end_row = start_row + 14

                    ws.merge_cells(start_row=start_row, start_column=1, end_row=end_row, end_column=1)
                    ws.merge_cells(start_row=start_row, start_column=2, end_row=end_row, end_column=2)
                    ws.merge_cells(start_row=start_row, start_column=4, end_row=end_row, end_column=4)

                    ws.add_image(excel_img, f"A{start_row}")
                    ws.cell(row=start_row, column=2, value=ref)
                    ws.cell(row=start_row, column=4, value="")

                    for col in [2, 4]:
                        cell = ws.cell(row=start_row, column=col)
                        cell.alignment = center_alignment
                        cell.border = thin_border

                    for i in range(15):
                        row = start_row + i
                        if i < len(color_list):
                            ws.cell(row=row, column=3, value=color_list[i])

                        for col in range(1, 5):
                            cell = ws.cell(row=row, column=col)
                            cell.alignment = center_alignment
                            cell.border = thin_border
                    
                    references_existantes.add(ref)
                    images_ajoutees += 1

                # Préparer le fichier pour le téléchargement
                output = io.BytesIO()
                wb.save(output)
                output.seek(0)
                
                st.session_state['excel_data'] = output
                st.session_state['images_ajoutees'] = images_ajoutees

# Bouton de téléchargement (s'affiche quand c'est prêt)
if 'excel_data' in st.session_state:
    st.success(f"✅ Opération réussie ! {st.session_state['images_ajoutees']} nouvelle(s) image(s) ajoutée(s).")
    nom_fichier = f"catalogue_final_{random.randint(1000, 9999)}.xlsx"
    st.download_button(
        label="📥 Télécharger le fichier Excel mis à jour",
        data=st.session_state['excel_data'],
        file_name=nom_fichier,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )