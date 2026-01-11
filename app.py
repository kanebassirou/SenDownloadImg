import streamlit as st
import pandas as pd
import requests
import os
import time
import shutil

# Configuration de la page
st.set_page_config(
    page_title="Téléchargeur d'Images",
    page_icon="⬇️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Styles CSS personnalisés ---
st.markdown("""
<style>
    .main {
        background-color: #f8f9fa;
    }
    .stButton>button {
        width: 100%;
        background-color: #007bff;
        color: white;
        border: none;
        border-radius: 5px;
        padding: 10px 20px;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #0056b3;
    }
    .success-box {
        padding: 1rem;
        border-radius: 5px;
        background-color: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
        margin-bottom: 1rem;
    }
    .error-box {
        padding: 1rem;
        border-radius: 5px;
        background-color: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
        margin-bottom: 1rem;
    }
    h1 {
        color: #343a40;
    }
    .stMetric {
        background-color: white;
        padding: 15px;
        border-radius: 8px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Application principale
def main():
    st.title("⬇️ Téléchargeur Automatique de Photos")
    st.markdown("---")

    with st.container():
        st.write("### 📂 Configuration")
        
        col1, col2 = st.columns(2)
        
        with col1:
            uploaded_file = st.file_uploader(
                "Choisissez le fichier Excel (.xlsx)", 
                type=["xlsx"],
                help="Le fichier doit contenir les colonnes 'NOM_PHOTO' et 'URL_PHOTO'"
            )
        
        with col2:
            output_folder = st.text_input(
                "Nom du dossier de destination", 
                value="photos_telechargees",
                help="Les images seront sauvegardées dans ce dossier."
            )

    st.markdown("---")

    if uploaded_file and output_folder:
        try:
            df = pd.read_excel(uploaded_file)
            
            # Validation des colonnes
            required_columns = ["NOM_PHOTO", "URL_PHOTO"]
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"❌ Colonnes manquantes dans le fichier Excel : {', '.join(missing_columns)}")
                st.info("Le fichier doit obligatoirement avoir les colonnes : 'NOM_PHOTO' et 'URL_PHOTO'")
            else:
                st.write("### 📊 Aperçu des données")
                st.dataframe(df.head(), use_container_width=True)
                
                total_files = len(df)
                st.info(f"📁 {total_files} lignes trouvées dans le fichier.")

                if st.button("🚀 Lancer le téléchargement"):
                    # Création du dossier
                    try:
                        os.makedirs(output_folder, exist_ok=True)
                        st.toast(f"Dossier '{output_folder}' prêt !", icon="✅")
                    except Exception as e:
                        st.error(f"Erreur lors de la création du dossier : {e}")
                        return

                    # Initialisation des compteurs et barre de progression
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    col_m1, col_m2, col_m3 = st.columns(3)
                    metric_success = col_m1.empty()
                    metric_error = col_m2.empty()
                    metric_total = col_m3.empty()
                    
                    success_count = 0
                    error_count = 0
                    
                    logs = []

                    # Boucle de téléchargement
                    for index, row in df.iterrows():
                        nom_photo = str(row["NOM_PHOTO"]).strip()
                        url = row["URL_PHOTO"]
                        
                        # Nettoyage nom de fichier (sécurité basique)
                        forbidden_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
                        for char in forbidden_chars:
                            nom_photo = nom_photo.replace(char, '_')
                        
                        # Vérification extension
                        if not nom_photo.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                            nom_photo += ".png" # Extension par défaut si absente

                        current_step = index + 1
                        status_text.text(f"Traitement : {nom_photo} ({current_step}/{total_files})")
                        progress_bar.progress(current_step / total_files)

                        if pd.isna(url) or str(url).strip() == "":
                            error_count += 1
                            logs.append(f"⚠️ Ligne {current_step}: URL manquante pour {nom_photo}")
                            continue

                        try:
                            response = requests.get(url, stream=True, timeout=10)
                            if response.status_code == 200:
                                file_path = os.path.join(output_folder, nom_photo)
                                with open(file_path, "wb") as f:
                                    f.write(response.content)
                                success_count += 1
                            else:
                                error_count += 1
                                logs.append(f"❌ Erreur HTTP {response.status_code} pour {nom_photo}")
                        except Exception as e:
                            error_count += 1
                            logs.append(f"❌ Exception pour {nom_photo}: {str(e)}")
                        
                        # Mise à jour des métriques en temps réel
                        metric_success.metric("Succès", success_count)
                        metric_error.metric("Erreurs", error_count)
                        metric_total.metric("Traités", current_step)

                    # Fin du processus
                    progress_bar.progress(100)
                    status_text.text("✅ Opération terminée !")
                    
                    st.balloons()
                    
                    st.success(f"Opération terminée ! {success_count} images téléchargées avec succès.")
                    
                    if error_count > 0:
                        with st.expander("Voir les erreurs"):
                            for log in logs:
                                st.write(log)
                                
                    st.write(f"📂 Les fichiers sont disponibles dans : **{os.path.abspath(output_folder)}**")

                    # Création de l'archive ZIP pour le téléchargement
                    shutil.make_archive(output_folder, 'zip', output_folder)
                    
                    with open(f"{output_folder}.zip", "rb") as f:
                        st.download_button(
                            label="📥 Télécharger le dossier compressé (ZIP)",
                            data=f,
                            file_name=f"{output_folder}.zip",
                            mime="application/zip"
                        )

        except Exception as e:
            st.error(f"Une erreur est survenue lors de la lecture du fichier : {e}")

    elif not uploaded_file:
         st.info("👋 Veuillez charger un fichier pour commencer.")

if __name__ == "__main__":
    main()
