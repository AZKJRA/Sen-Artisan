# Sen Artisan Premium

Plateforme Django premium de mise en relation entre artisans qualifies et clients au Senegal.

## Stack

- Django 5 + SQLite3
- API JSON native Django
- Bootstrap + Tailwind CSS + jQuery
- Dashboards client, artisan et admin
- Geolocalisation simple par latitude/longitude
- Devis automatique, messagerie, avis, paiements mobiles simules

## Lancer le projet

```bash
python manage.py migrate
python manage.py seed_demo
python manage.py runserver
```

## Comptes de demonstration

- Admin : `admin / AdminPass123!`
- Artisan : `artisan_demo / DemoPass123!`
- Client : `client_demo / DemoPass123!`

## Points d'extension

- Brancher les APIs reelles Wave / Orange Money
- Ajouter des websockets Django Channels pour du vrai temps reel socket
- Connecter une carte geographique complete et un service SMS/OTP

## Mise à jour V10 White Premium

Cette version corrige la visibilité du header et de la navbar :

- Header converti en fond blanc premium avec effet blur.
- Liens de navigation renforcés en couleur foncée et gras.
- Menu mobile rendu visible avec fond blanc et boutons pleine largeur.
- Icône hamburger corrigée pour être visible sur fond blanc.
- Interface générale éclaircie avec cartes blanches, ombres douces et meilleur contraste.

Fichier principal modifié : `static/css/premium.css`.
