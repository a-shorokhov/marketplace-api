from fastapi import Depends

from core.exceptions import (
    ProductNotFoundException,
    ReviewAccessDeniedException,
    ReviewAlreadyExistsException,
    ReviewNotFoundException,
)
from repositories.products import ProductRepository
from repositories.reviews import ReviewAlreadyExistsError, ReviewRepository
from schemas.reviews import CreateReviewRequest, UpdateReviewRequest


class ReviewService:
    def __init__(
        self,
        repository: ReviewRepository = Depends(),
        product_repository: ProductRepository = Depends(),
    ):
        self.repository = repository
        self.product_repository = product_repository

    async def create_review(self, product_id: int, user_id: int, raw_review: CreateReviewRequest):
        if await self.product_repository.get_product_by_id(product_id) is None:
            raise ProductNotFoundException()

        try:
            return await self.repository.create_review(
                user_id=user_id,
                product_id=product_id,
                rating=raw_review.rating,
                comment=raw_review.comment,
            )
        except ReviewAlreadyExistsError:
            raise ReviewAlreadyExistsException()

    async def get_reviews_by_product(
        self,
        product_id: int,
        min_rating: int | None = None,
        max_rating: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        if await self.product_repository.get_product_by_id(product_id) is None:
            raise ProductNotFoundException()

        return await self.repository.get_reviews_by_product(
            product_id=product_id,
            min_rating=min_rating,
            max_rating=max_rating,
            limit=limit,
            offset=offset,
        )

    async def get_review_by_id(self, review_id: int):
        review = await self.repository.get_review_by_id(review_id)

        if review is None:
            raise ReviewNotFoundException()

        return review

    async def edit_review(self, review_id: int, user_id: int, upd_data: UpdateReviewRequest):
        review = await self.repository.get_review_by_id(review_id)

        if review is None:
            raise ReviewNotFoundException()

        if review["user_id"] != user_id:
            raise ReviewAccessDeniedException()

        clear_dict = upd_data.model_dump(exclude_unset=True)
        review = await self.repository.edit_review(review_id, clear_dict)

        if review is None:
            raise ReviewNotFoundException()

        return review

    async def delete_review(self, review_id: int, user_id: int):
        review = await self.repository.get_review_by_id(review_id)

        if review is None:
            raise ReviewNotFoundException()

        if review["user_id"] != user_id:
            raise ReviewAccessDeniedException()

        await self.repository.delete_review(review_id)

        return {
            "success": True,
            "message": "Отзыв удалён",
        }
