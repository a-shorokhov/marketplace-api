from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from core.database import get_db
from models.reviews import Review


class ReviewAlreadyExistsError(Exception):
    pass


class ReviewRepository:
    def __init__(self, db: Session = Depends(get_db)):
        self.db = db

    @staticmethod
    def _to_dict(review: Review):
        return {
            "id": review.id,
            "user_id": review.user_id,
            "product_id": review.product_id,
            "rating": review.rating,
            "comment": review.comment,
            "created_at": review.created_at,
        }

    def _commit(self):
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            constraint = getattr(getattr(exc.orig, "diag", None), "constraint_name", None)
            if getattr(exc.orig, "pgcode", None) == "23505" and constraint == "uq_review_user_product":
                raise ReviewAlreadyExistsError from None
            raise
        except SQLAlchemyError:
            self.db.rollback()
            raise

    def create_review(self, user_id: int, product_id: int, rating: int, comment: str | None):
        review = Review(
            user_id=user_id,
            product_id=product_id,
            rating=rating,
            comment=comment,
        )
        self.db.add(review)
        self._commit()
        self.db.refresh(review)
        return self._to_dict(review)

    def get_reviews_by_product(
        self,
        product_id: int,
        min_rating: int | None = None,
        max_rating: int | None = None,
        limit: int = 20,
        offset: int = 0,
    ):
        stmt = select(Review).where(Review.product_id == product_id).order_by(Review.id)
        if min_rating is not None:
            stmt = stmt.where(Review.rating >= min_rating)
        if max_rating is not None:
            stmt = stmt.where(Review.rating <= max_rating)
        stmt = stmt.limit(limit).offset(offset)
        reviews = self.db.scalars(stmt).all()
        return [self._to_dict(review) for review in reviews]

    def get_review_by_id(self, review_id: int):
        review = self.db.get(Review, review_id)
        return self._to_dict(review) if review is not None else None

    def edit_review(self, review_id: int, upd_data: dict):
        review = self.db.get(Review, review_id)
        if review is None:
            return None
        for key, value in upd_data.items():
            setattr(review, key, value)
        self._commit()
        self.db.refresh(review)
        return self._to_dict(review)

    def delete_review(self, review_id: int):
        review = self.db.get(Review, review_id)
        if review is not None:
            self.db.delete(review)
            self._commit()
