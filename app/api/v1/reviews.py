from typing import Optional

from fastapi import APIRouter, Depends, Query

from core.depends import get_current_user
from schemas.common import MessageResponse
from schemas.reviews import (
    CreateReviewRequest,
    ReviewResponse,
    UpdateReviewRequest,
)
from services.reviews import ReviewService


router = APIRouter(tags=["reviews"])


@router.get("/products/{product_id}/reviews", response_model=list[ReviewResponse])
async def get_product_reviews(
    product_id: int,
    min_rating: Optional[int] = Query(default=None, ge=1, le=5),
    max_rating: Optional[int] = Query(default=None, ge=1, le=5),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: ReviewService = Depends(),
):
    return await service.get_reviews_by_product(
        product_id=product_id,
        min_rating=min_rating,
        max_rating=max_rating,
        limit=limit,
        offset=offset,
    )


@router.get("/reviews/{review_id}", response_model=ReviewResponse)
async def get_review_by_id(
    review_id: int,
    service: ReviewService = Depends(),
):
    return await service.get_review_by_id(review_id)


@router.post("/products/{product_id}/reviews", status_code=201, response_model=ReviewResponse)
async def create_review(
    product_id: int,
    raw_review: CreateReviewRequest,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.create_review(product_id, current_user["id"], raw_review)


@router.put("/reviews/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: int,
    upd_data: UpdateReviewRequest,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.edit_review(review_id, current_user["id"], upd_data)


@router.delete("/reviews/{review_id}", response_model=MessageResponse)
async def delete_review(
    review_id: int,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return await service.delete_review(review_id, current_user["id"])
