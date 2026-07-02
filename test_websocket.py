import asyncio
import websockets
import json

async def listen():
    print("=== EVENTPRO CI - Testeur de Notifications WebSocket ===")
    event_id = input("Entrez l'ID de l'événement à écouter (ex: 1) : ").strip()
    if not event_id:
        print("ID invalide.")
        return

    token = input("Entrez votre jeton d'accès JWT (optionnel pour lecture seule) : ").strip()
    
    url = f"ws://127.0.0.1:8000/ws/events/{event_id}/"
    if token:
        url += f"?token={token}"
        
    print(f"\nConnexion à {url}...")
    try:
        async with websockets.connect(url) as websocket:
            print("\n[SUCCÈS] Connexion WebSocket établie ! Écoute en cours (Ctrl+C pour quitter)...\n")
            while True:
                message = await websocket.recv()
                data = json.loads(message)
                print("🔔 [NOTIFICATION EN TEMPS RÉEL]")
                print(json.dumps(data, indent=4, ensure_ascii=False))
                print("-" * 40 + "\n")
    except ConnectionRefusedError:
        print("\n[ERREUR] Connexion refusée. Assurez-vous que le serveur tourne (ex: python manage.py runserver ou daphne) sur le port 8000.")
    except websockets.exceptions.InvalidStatusCode as e:
        print(f"\n[ERREUR] Code d'état invalide lors du handshake : {e.status_code}. Vérifiez l'ID de l'événement ou le jeton JWT.")
    except Exception as e:
        print(f"\n[ERREUR] Une exception est survenue : {e}")

if __name__ == "__main__":
    try:
        asyncio.run(listen())
    except KeyboardInterrupt:
        print("\nArrêt de l'écoute WebSocket. À bientôt !")
