import json

from aiosqlite import IntegrityError
from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.concurrency import asynccontextmanager
from fastapi.encoders import jsonable_encoder
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from src.databases import create_all_tables, get_db
from src.models import UserModel
from src.redis import redis_client
from src.schemas import UserCreate, UserRead, UserUpdate


@asynccontextmanager
async def lifespan(app=FastAPI):
    await create_all_tables()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/user/{user_id}", response_model=UserRead)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):

    cache_key = f"user:{user_id}"
    if cached := await redis_client.get(cache_key):
        return json.loads(cached)

    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    if not (user := result.scalars().first()):
        raise HTTPException(status_code=404, detail="Item not found")

    user = jsonable_encoder(user)
    await redis_client.setex(cache_key, 300, json.dumps(user))

    return user


@app.post("/user")
async def create_user(user_create: UserCreate, db: AsyncSession = Depends(get_db)):
    new_user = UserModel(**user_create.dict())
    db.add(new_user)

    try:
        await db.commit()
        await db.refresh(new_user)
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=f"Email already in use: ({str(e)})")

    await redis_client.setex(
        f"user:{new_user.id}", 300, json.dumps(jsonable_encoder(new_user))
    )

    return new_user


@app.put("/user/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int = Path(..., ge=1),
    user_update: UserUpdate = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.email = user_update.email
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=400, detail="Email already in use")

    payload = jsonable_encoder(user)
    await redis_client.setex(f"user:{user_id}", 300, json.dumps(payload))

    return payload
