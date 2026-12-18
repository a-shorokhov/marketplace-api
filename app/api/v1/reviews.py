from fastapi import APIRouter, Depends

from core.depends import get_current_user
from schemas.reviews import (
    CreateReviewRequest,
    ReviewResponse,
    UpdateReviewRequest,
)
from services.reviews import ReviewService


router = APIRouter(tags=["reviews"])


@router.get("/products/{product_id}/reviews", response_model=list[ReviewResponse])
def get_product_reviews(
    product_id: int,
    service: ReviewService = Depends(),
):
    return service.get_reviews_by_product(product_id)


@router.get("/reviews/{review_id}", response_model=ReviewResponse)
def get_review_by_id(
    review_id: int,
    service: ReviewService = Depends(),
):
    return service.get_review_by_id(review_id)


@router.post("/products/{product_id}/reviews", status_code=201, response_model=ReviewResponse)
def create_review(
    product_id: int,
    raw_review: CreateReviewRequest,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.create_review(product_id, current_user["id"], raw_review)


@router.put("/reviews/{review_id}", response_model=ReviewResponse)
def update_review(
    review_id: int,
    upd_data: UpdateReviewRequest,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.edit_review(review_id, current_user["id"], upd_data)


@router.delete("/reviews/{review_id}")
def delete_review(
    review_id: int,
    service: ReviewService = Depends(),
    current_user: dict = Depends(get_current_user),
):
    return service.delete_review(review_id, current_user["id"])
