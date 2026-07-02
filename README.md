# EVENTPRO CI — Plateforme de Gestion d'Événements et Billetterie en Ligne

EVENTPRO CI est une plateforme backend robuste et performante conçue pour moderniser la gestion d'événements culturels, sportifs et professionnels en Côte d'Ivoire. Elle remplace les processus manuels par des solutions numériques modernes en intégrant des fonctionnalités en temps réel pour le suivi des billets et des statuts d'événements.

---

## 🛠️ Stack Technique Imposée

- **Framework principal** : Django 4.2 LTS & Django REST Framework
- **Temps réel** : Django Channels 4.x + WebSockets
- **Message Broker** : Redis (via `channels-redis`)
- **Authentification** : JWT (via `djangorestframework-simplejwt`)
- **Base de données** : SQLite (légère, transactionnelle et optimisée)

---

## 📋 Fonctionnalités Majeures

1. **Gestion des Événements** :
   - CRUD complet des événements (titre, description, date, lieu, capacité max).
   - Statuts de cycle de vie : `brouillon`, `publié`, `annulé`, `terminé`.
   - Permissions : Seul l'organisateur créateur ou l'administrateur peut modifier/supprimer ou voir un événement en `brouillon`.

2. **Gestion des Billets & Réservations** :
   - Création de catégories de billets par événement (VIP, Standard, Catégorie étudiant) avec prix et quotas.
   - Réservations sécurisées avec génération de code unique UUID à la création.
   - **Protection anti-double réservation** : Verrouillage transactionnel SQL concurrent (`select_for_update`) pour garantir le respect strict des quotas même sous forte charge simultanée.
   - Annulation de réservation libérant automatiquement le quota de places disponibles.

3. **Authentification & Rôles** :
   - Inscription et connexion sécurisées via JWT (Jetons d'accès et de rafraîchissement).
   - Profil de l'utilisateur connecté sur `/api/users/me/`.
   - Trois rôles distincts : `Administrateur`, `Organisateur`, `Participant`.

4. **Notifications Temps Réel (WebSockets)** :
   - Connexion WebSocket par événement : `ws://127.0.0.1:8000/ws/events/<event_id>/`.
   - Authentification JWT du WebSocket via le paramètre de requête `?token=...`.
   - Notifications instantanées diffusées à tous les abonnés lors des changements de statut de l'événement.
   - Mises à jour en direct du nombre de places restantes disponibles dès qu'une réservation est validée ou annulée.

5. **Tableau de Bord de l'Organisateur** :
   - Endpoint dédié `/api/events/<event_id>/dashboard/` fournissant :
     - Le nombre total de billets vendus.
     - Les recettes totales cumulées en FCFA.
     - La liste complète des participants avec leur identité et statut de paiement.

---

## 🗄️ Schéma de la Base de Données

Le schéma relationnel est optimisé et structuré comme suit :

```mermaid
erDiagram
    USER ||--o{ EVENT : "organise"
    USER ||--o{ TICKET_RESERVATION : "reserve"
    EVENT ||--o{ TICKET_CATEGORY : "possede"
    TICKET_CATEGORY ||--o{ TICKET_RESERVATION : "concerne"

    USER {
        int id PK
        string username
        string email
        string password
        string role "admin | organizer | participant"
    }

    EVENT {
        int id PK
        string title
        string description
        datetime date
        string location
        int max_capacity
        int organizer_id FK
        string status "brouillon | publié | annulé | terminé"
    }

    TICKET_CATEGORY {
        int id PK
        int event_id FK
        string name "Standard | VIP | Catégorie étudiant"
        decimal price
        int quota
    }

    TICKET_RESERVATION {
        int id PK
        int ticket_category_id FK
        int user_id FK
        uuid ticket_code UK
        datetime reserved_at
        boolean is_cancelled
        string payment_status "pending | paid | cancelled"
    }
```

---

## 🚀 Installation et Lancement

### Prerequis
- **Python 3.12+**
- **Redis** installé et démarré sur le port standard `6379`.

### 1. Cloner le projet et se positionner dans le dossier
```bash
git clone <lien-du-depot>
cd eventproCI
```

### 2. Initialiser et Activer l'environnement virtuel
Sur Windows (PowerShell) :
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Installer les dépendances
```bash
pip install -r requirements.txt
```

### 4. Exécuter les migrations de la base de données
```bash
python manage.py makemigrations users
python manage.py makemigrations events
python manage.py makemigrations tickets
python manage.py migrate
```

### 5. Lancer le serveur de développement (Daphne/ASGI)
```bash
python manage.py runserver
```
Le serveur démarrera à l'adresse suivante : [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

---

## 🧪 Exécution des Tests Automatisés

Pour exécuter la suite complète de 12 tests unitaires (couvrant l'authentification JWT, les droits d'accès, les réservations concurrentes et les quotas) :
```bash
python manage.py test
```

---

## 📡 Documentation des API REST

### Authentification & Profils (`/api/users/`)
- **POST** `/api/users/signup/` : Inscription (Champs requis : `username`, `password`, `email`, `role`).
- **POST** `/api/users/login/` : Connexion JWT (Retourne `access` et `refresh`).
- **POST** `/api/users/token/refresh/` : Rafraîchir le jeton JWT.
- **GET** `/api/users/me/` : Informations de l'utilisateur connecté (Nécessite le Header `Authorization: Bearer <access_token>`).

### Événements (`/api/events/`)
- **GET** `/api/events/` : Lister les événements (Affiche les événements publiés pour tous, et les brouillons uniquement à leur organisateur).
- **POST** `/api/events/` : Créer un événement (Réservé aux `organizer` et `admin`).
- **GET** `/api/events/<id>/` : Détails d'un événement.
- **PUT/PATCH** `/api/events/<id>/` : Modifier un événement (Réservé au créateur ou `admin`).
- **DELETE** `/api/events/<id>/` : Supprimer un événement (Réservé au créateur ou `admin`).
- **GET** `/api/events/<id>/dashboard/` : Tableau de bord de l'organisateur (Réservé au créateur ou `admin`).

### Billets & Tarifs (`/api/tickets/categories/`)
- **GET** `/api/tickets/categories/` : Lister les catégories de billets de l'événement.
- **POST** `/api/tickets/categories/` : Créer une catégorie de billet ( VIP, Standard, étudiant avec prix/quota. Réservé à l'organisateur).

### Réservations (`/api/tickets/reservations/`)
- **POST** `/api/tickets/reservations/` : Réserver un billet (Champs requis : `ticket_category` ID. Réservé aux participants connectés).
- **GET** `/api/tickets/reservations/` : Lister les réservations de l'utilisateur connecté (Les admins voient tout).
- **POST** `/api/tickets/reservations/<id>/cancel/` : Annuler une réservation (Réservé à l'auteur ou `admin`, libère le quota).

---

## 🔔 Tester la WebSocket Temps Réel

Nous fournissons un script interactif `test_websocket.py` pour tester facilement le WebSocket et recevoir les notifications en temps réel.

1. Démarrez le serveur Django avec `python manage.py runserver`.
2. Lancez le script de test dans un autre terminal :
   ```bash
   python test_websocket.py
   ```
3. Saisissez l'ID de l'événement à observer.
4. Effectuez des réservations, des annulations ou des changements de statut d'événement depuis Postman : vous verrez instantanément les notifications s'afficher en temps réel sur la console !
