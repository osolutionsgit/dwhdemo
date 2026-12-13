from ninja import NinjaAPI
from ninja_jwt.authentication import JWTAuth
from ninja_extra import NinjaExtraAPI
from ninja_jwt.controller import NinjaJWTDefaultController

from warehouse.api import router as warehouse_router

api = NinjaExtraAPI(
    title="API",
    version="1.0.0",
    urls_namespace="ninja_api",
)

api.register_controllers(NinjaJWTDefaultController)


# Include the routers
api.add_router("/warehouse", warehouse_router)
