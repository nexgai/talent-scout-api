from fastapi import APIRouter
from typing import Optional
from datetime import datetime

router = APIRouter(prefix="/search", tags=["Jobs"])