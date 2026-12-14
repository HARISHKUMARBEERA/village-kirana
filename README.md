# Village Kirana

Online grocery ordering and delivery platform for village communities.

## Foundation status

- FastAPI API with health check and JWT-based customer registration/login
- MongoDB connection and index initialization script
- Monorepo folders for customer, admin, and delivery web apps
- Docker Compose development services and an Nginx reverse-proxy template

## Run locally

1. Copy `backend/.env.example` to `backend/.env` and replace `JWT_SECRET_KEY`.
2. From this folder, run `docker compose up --build`.
3. Open API docs at `http://localhost:8000/docs`; the health endpoint is `GET /health`.

To create database indexes after MongoDB is available:

```powershell
cd backend
python -m scripts.init_db
```

To create the admin account, set private `ADMIN_EMAIL` and `ADMIN_PASSWORD` values in `backend/.env`, then run the same initialization command. The repository only contains placeholders; never commit real credentials or place them in frontend code.

The API creates the unique email index at startup. If existing duplicate emails prevent startup, resolve those records before restarting. Set a unique random `JWT_SECRET_KEY` of at least 32 characters in `backend/.env`; rotating it invalidates existing tokens. `GET /api/v1/auth/me` accepts a bearer token and returns the current user.

Each frontend is an independent Vite app. In `frontend/customer-app`, `frontend/admin-dashboard`, or `frontend/delivery-dashboard`, run `npm install` followed by `npm run dev`. Their default ports are 5173, 5174, and 5175 respectively. They are starter screens and are not yet connected to the API.

See [DATABASE.md](DATABASE.md) for the planned collection fields and relationships.

## Next implementation order

1. Add user roles and protected admin routes.
2. Implement category, product, and inventory modules.
3. Scaffold the three Vite React applications and connect them to the API.
4. Build cart, checkout, orders, delivery, and payment workflows.
