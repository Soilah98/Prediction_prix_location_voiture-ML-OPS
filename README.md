![Python](https://img.shields.io/badge/Python-3.12+-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Interface-FF4B4B?logo=streamlit&logoColor=white)
![AWS EC2](https://img.shields.io/badge/AWS-EC2-FF9900?logo=amazonec2&logoColor=white)
![AWS S3](https://img.shields.io/badge/AWS-S3-569A31?logo=amazons3&logoColor=white)
![AWS IAM](https://img.shields.io/badge/AWS-IAM-DD344C?logo=amazonaws&logoColor=white)
![AWS Cloud](https://img.shields.io/badge/AWS-Cloud-232F3E?logo=amazonaws&logoColor=white)
![MLflow](https://img.shields.io/badge/MLflow-Tracking-0194E2?logo=mlflow&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Containerization-2496ED?logo=docker&logoColor=white)
![Git](https://img.shields.io/badge/Git-Version_Control-F05032?logo=git&logoColor=white)


# Rental Car : estimateur de prix journalier (MLOps de bout en bout)

Projet MLOps qui prédit le **prix journalier de location d'une voiture** à partir de ses caractéristiques, et qui couvre tout le cycle : base de données, entraînement, suivi d'expériences, registre de modèles, API, interface et déploiement sur AWS.

> Le but du projet est la **chaîne MLOps** (suivi, registre, déploiement), pas la performance maximale du modèle.

## Contexte

- **Besoin** : estimer le prix journalier d'une voiture de location à partir de 12 caractéristiques (marque, kilométrage, année de première immatriculation, puissance, carburant, options, etc.).
- **Données** : un jeu de données CSV d'environ 9 000 véhicules (années d'immatriculation de 2010 à 2024), chargé dans PostgreSQL.
- **Contrainte de départ** : l'architecture prévue hébergeait MLflow, FastAPI et Streamlit sur Hugging Face Spaces. Les Spaces Docker étant devenus payants, MLflow, l'API et l'interface ont été déployés sur une instance **AWS EC2**.

## Architecture

```mermaid
flowchart LR
    CSV[rental_car.csv] -->|ETL| NEON_DATA[(Neon PostgreSQL<br/>données métier)]
    NEON_DATA --> TRAIN[Notebook d'entraînement<br/>sur le poste local]
    TRAIN -->|HTTP via tunnel SSH| MLFLOW

    subgraph EC2[AWS EC2]
        MLFLOW[MLflow server<br/>service systemd]
        subgraph DOCKER[Docker Compose]
            API[FastAPI<br/>charge le modèle champion]
            UI[Streamlit]
        end
        API -->|host.docker.internal:5000| MLFLOW
        UI -->|http://api:8000| API
    end

    MLFLOW -->|métadonnées| NEON_META[(Neon PostgreSQL<br/>base MLflow)]
    MLFLOW -->|artefacts, rôle IAM| S3[(Amazon S3)]
    USER([Navigateur]) -->|port 8501| UI
```

| Composant | Rôle |
|---|---|
| **Neon (PostgreSQL)** | Données métier, et base de métadonnées MLflow (deux bases distinctes) |
| **MLflow** | Suivi des expériences, registre de modèles, alias de déploiement |
| **Amazon S3** | Stockage des artefacts (modèles entraînés) |
| **EC2** | Héberge MLflow (systemd) et les conteneurs (Docker Compose) |
| **Rôle IAM** | Donne à l'instance l'accès au seul bucket S3 du projet, sans clé stockée |
| **FastAPI** | Charge le modèle `champion` et expose `/predict` avec validation des entrées |
| **Streamlit** | Formulaire de saisie et affichage du prix estimé |

## Étapes réalisées

1. **Cadrage AWS** : budget de suivi des coûts, utilisateur IAM, droits S3.
2. **Stockage** : bucket S3 pour les artefacts, base Neon pour les métadonnées MLflow.
3. **Sécurité** : rôle IAM limité à un bucket (principe du moindre privilège), groupe de sécurité restreint à une IP, accès SSH par paire de clés.
4. **Serveur MLflow** : installation sur EC2, lancement en service `systemd` (redémarrage automatique), `--serve-artifacts` pour que les clients n'aient pas besoin de clés AWS, `--allowed-hosts` pour la protection DNS rebinding.
5. **Entraînement** : pipeline scikit-learn (imputation, encodage, modèle) comparant un **Random Forest** et un **XGBoost**, avec suivi dans MLflow.
6. **Registre** : modèles enregistrés avec signature et exemple d'entrée, déploiement piloté par l'alias `champion`.
7. **API** : FastAPI avec validation Pydantic (catégories connues, plages numériques d'entraînement), route `/reload` pour changer de modèle sans reconstruire l'image.
8. **Interface** : Streamlit, formulaire généré à partir des valeurs autorisées renvoyées par l'API.
9. **Déploiement** : Docker Compose sur EC2, avec limites de mémoire et healthcheck.
10. **Durcissement** : IP Elastic, fermeture du port MLflow au public (accès par tunnel SSH), budget mensuel.

## Résultats

Comparaison sur le **même jeu de test** (à compléter avec tes valeurs) :

| Modèle | MAE | RMSE | R² |
|---|---|---|---|
| Random Forest|3.793 |5.365  | 0.984|
| XGBoost |1.212|2.482|0.997|

- **Modèle servi** : XGBoost (meilleures métriques sur le jeu de test).
- **Contrôle de cohérence** : une même ligne de test donne le même prix en local et via l'application (écart de l'ordre de la précision `float32` de XGBoost).

## Infrastructure AWS

<details>
<summary> Voir les captures d'ecran du projet </summary>

**Le rôle de l'instance donne accès à un seul bucket S3, sans aucune clé d'accès stockée sur le serveur.**
![Politique IAM du rôle EC2](docs/images/role_iam.png)

**Seul le SSH (depuis une IP unique) et le trafic web sont ouverts ; le port de MLflow n'est pas exposé sur Internet.**
![Règles entrantes du groupe de sécurité](docs/images/security_groupe.png)

**Les modèles entraînés sont stockés dans S3, pas sur le disque de l'instance.**
![Artefacts MLflow dans le bucket S3](docs/images/Buckets3.png)

**Le déploiement tourne sur une instance EC2 `t3.small` en cours d'exécution.**
![Instance EC2](docs/images/instance_ec2.png)

**Les conteneurs de l'API et de l'interface sont en bonne santé, et MLflow tourne comme service systemd.**
![Docker Compose et systemd](docs/images/docker_healthy.png)

**Le modèle servi est désigné par l'alias `champion` dans le registre, ce qui permet de changer de version sans toucher au code.**
![Registre de modèles MLflow](docs/images/modele_registry.png)

**Un budget mensuel alerte avant toute dépense inattendue.**
![AWS Budgets](docs/images/budget.png)

### **Interface Streamlit**
![Dashboard](docs/images/estimateur%20prix%20.png)

</details>

## Lancer le projet

**Accéder à MLflow** (le port 5000 n'est pas exposé publiquement) :

```bash
ssh -N mlflow-tunnel          # tunnel vers MLflow, à laisser ouvert
# puis http://localhost:5000
```

**Déployer l'application** :

```bash
rsync -av --exclude __pycache__ --exclude .env --exclude .venv \
  docker-compose.yml api app <hote-ssh>:~/rental-car/

ssh <hote-ssh>
cd ~/rental-car && docker compose up -d --build
docker compose ps
```

**Changer le modèle servi** (sans reconstruire l'image) :

```python
client.set_registered_model_alias("rental-car-pricing", "champion", version=N)
```

puis `POST /reload` sur l'API. Si la nouvelle version utilise d'autres bibliothèques, mets d'abord à jour `api/requirements.txt` et reconstruis l'image.

## Structure du dépôt

```
.
├── 01_notebook
│   ├── 00_test.ipynb
│   ├── EDA.ipynb
│   ├── ETL.ipynb
│   ├── clean_nb.ipynb
│   └── train.ipynb
├── README.md
├── api
│   ├── Dockerfile
│   ├── main.py                  # FastAPI : /health, /options, /predict, /reload
│   ├── options.json             # valeurs autorisées et plages d'entraînement
│   └── requirements.txt
├── app
│   ├── Dockerfile
│   ├── app.py
│   └── requirements.txt
├── docker-compose.yml
├── docs
│   └── images
│       ├── Buckets3.png
│       ├── Runs experimentation.png
│       ├── budget.png
│       ├── docker ps.png
│       ├── docker_healthy.png
│       ├── Interface_streamli.png
│       ├── instance_ec2.png
│       ├── modele_registry.png
│       ├── role_iam.png
│       └── security_groupe.png
├── pyproject.toml
└── uv.lock
```

## Décisions techniques

- **Un seul modèle enregistré, plusieurs versions** : le nom du registre représente le cas d'usage, les algorithmes sont des versions. L'API ne connaît que `rental-car-pricing@champion`.
- **Rôle IAM plutôt que clés d'accès** : aucune clé AWS sur le serveur ni dans les conteneurs.
- **Prétraitement dans le pipeline** : l'API n'a rien à recoder et le risque de décalage entre entraînement et service est réduit.
- **Validation des entrées** : un `OneHotEncoder(handle_unknown="ignore")` ignore silencieusement une catégorie inconnue, donc l'API refuse toute valeur absente des données d'entraînement. Un modèle à base d'arbres ne sait pas extrapoler, donc les valeurs numériques sont limitées aux plages vues à l'entraînement.
- **Versions épinglées** : mêmes versions de `scikit-learn`, `xgboost`, `numpy` et `pandas` à l'entraînement et dans l'image de l'API.
- **MLflow hors Docker** : en service `systemd` sur l'hôte, les conteneurs l'atteignent via `host.docker.internal`.

## Compétences acquises

- **AWS** : IAM (utilisateurs, rôles, politiques en ligne), S3, EC2, groupes de sécurité, Elastic IP, volumes EBS, Budgets.
- **MLOps** : suivi d'expériences, registre de modèles, signatures, alias de déploiement, reproductibilité par épinglage des versions.
- **Déploiement** : Docker, Docker Compose (réseaux internes, healthchecks, limites de mémoire), systemd, `rsync`, tunnel SSH.
- **API** : FastAPI, Pydantic, chargement de modèle au démarrage, rechargement à chaud.
- **Diagnostic** : lecture de logs (`journalctl`, `docker compose logs`), erreurs réseau (timeout contre refus), protection des hôtes de MLflow, saturation mémoire et disque.
- **Sécurité** : moindre privilège, gestion des secrets (`.env`, rotation d'un mot de passe exposé), réduction de la surface d'exposition.

## Limites et pistes d'amélioration

- **Données statiques** : pas de flux de nouvelles données, donc pas de supervision réelle en production.
- **Pas d'authentification** sur l'interface, et pas de HTTPS.
- **Instance unique** : pas de haute disponibilité.
- **Registre** : la version 2 de `rental-car-pricing` référence le modèle enregistré sous `rental-car-pricing-xgboost` (version 1). Ce second registre ne doit donc pas être supprimé.
- **Pistes** : supervision de dérive avec Evidently, alertes par e-mail, ré-entraînement planifié (Airflow ou tâche planifiée), migration vers ECS Fargate avec un Application Load Balancer, intégration continue.

## Sécurité

- Aucun secret dans le dépôt : `.env` est dans `.gitignore`, les notebooks ne contiennent pas de chaîne de connexion.
- Le port de MLflow n'est pas exposé sur Internet ; l'accès passe par un tunnel SSH.
- Les droits S3 de l'instance sont limités au bucket du projet.
