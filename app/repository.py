from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select

from app.catalog import CAMERA_CATALOG
from app.database import db
from app.models import PaymentTransaction, CameraOrder, TaskItem, TelegramUser, WebUser
from app.security import build_cipher, decrypt_text, encrypt_text, hash_password, verify_password


class Repository:
    def __init__(self, encryption_key: str) -> None:
        self.cipher = build_cipher(encryption_key)

    def register_telegram_user(self, telegram_id: int, username: str | None, full_name: str) -> tuple[bool, TelegramUser]:
        with db.session() as session:
            user = session.scalar(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))
            created = False
            encrypted_name = encrypt_text(self.cipher, full_name)
            if user is None:
                user = TelegramUser(
                    telegram_id=telegram_id,
                    username=username,
                    full_name_encrypted=encrypted_name,
                    balance_minor=0,
                )
                session.add(user)
                created = True
            else:
                user.username = username
                user.full_name_encrypted = encrypted_name
            session.commit()
            return created, user

    def get_telegram_user(self, telegram_id: int) -> TelegramUser | None:
        with db.session() as session:
            return session.scalar(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))

    def get_user_profile(self, telegram_id: int) -> dict[str, str | int] | None:
        user = self.get_telegram_user(telegram_id)
        if user is None:
            return None
        return {
            "telegram_id": user.telegram_id,
            "username": user.username or "немає",
            "full_name": decrypt_text(self.cipher, user.full_name_encrypted),
            "balance_minor": user.balance_minor,
        }

    def create_order(self, telegram_id: int, item_code: str, quantity: int) -> CameraOrder:
        menu_item = CAMERA_CATALOG[item_code]
        with db.session() as session:
            user = session.scalar(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))
            if user is None:
                raise ValueError("Користувача не знайдено")
            order = CameraOrder(
                user_id=user.id,
                item_code=item_code,
                item_name=menu_item["name"],
                quantity=quantity,
                total_minor=menu_item["price_minor"] * quantity,
                status="new",
            )
            session.add(order)
            session.commit()
            return order

    def create_payment(self, telegram_id: int, payload: str, amount_minor: int, currency: str) -> PaymentTransaction:
        with db.session() as session:
            user = session.scalar(select(TelegramUser).where(TelegramUser.telegram_id == telegram_id))
            if user is None:
                raise ValueError("Користувача не знайдено")
            payment = PaymentTransaction(
                user_id=user.id,
                payload=payload,
                amount_minor=amount_minor,
                currency=currency,
                status="pending",
            )
            session.add(payment)
            session.commit()
            return payment

    def mark_payment_success(
        self,
        payload: str,
        provider_payment_charge_id: str,
        telegram_payment_charge_id: str,
    ) -> PaymentTransaction | None:
        with db.session() as session:
            payment = session.scalar(select(PaymentTransaction).where(PaymentTransaction.payload == payload))
            if payment is None:
                return None
            if payment.status != "success":
                payment.status = "success"
                payment.provider_payment_charge_id = provider_payment_charge_id
                payment.telegram_payment_charge_id = telegram_payment_charge_id
                user = session.get(TelegramUser, payment.user_id)
                if user is not None:
                    user.balance_minor += payment.amount_minor
            session.commit()
            return payment

    def get_balance_minor(self, telegram_id: int) -> int | None:
        user = self.get_telegram_user(telegram_id)
        if user is None:
            return None
        return user.balance_minor

    def create_web_user(self, username: str, password: str) -> tuple[bool, WebUser | None]:
        with db.session() as session:
            existing = session.scalar(select(WebUser).where(WebUser.username == username))
            if existing is not None:
                return False, None
            user = WebUser(username=username, password_hash=hash_password(password))
            session.add(user)
            session.commit()
            return True, user

    def authenticate_web_user(self, username: str, password: str) -> WebUser | None:
        with db.session() as session:
            user = session.scalar(select(WebUser).where(WebUser.username == username))
            if user is None:
                return None
            if not verify_password(user.password_hash, password):
                return None
            return user

    def get_web_user(self, user_id: int) -> WebUser | None:
        with db.session() as session:
            return session.get(WebUser, user_id)

    def list_tasks(self) -> Sequence[TaskItem]:
        with db.session() as session:
            return list(session.scalars(select(TaskItem).order_by(TaskItem.created_at.desc())))

    def get_task(self, task_id: int) -> TaskItem | None:
        with db.session() as session:
            return session.get(TaskItem, task_id)

    def create_task(self, title: str, description: str, created_by: int | None) -> TaskItem:
        with db.session() as session:
            task = TaskItem(title=title, description=description, created_by=created_by)
            session.add(task)
            session.commit()
            return task

    def update_task(self, task_id: int, title: str, description: str) -> TaskItem | None:
        with db.session() as session:
            task = session.get(TaskItem, task_id)
            if task is None:
                return None
            task.title = title
            task.description = description
            session.commit()
            return task

    def delete_task(self, task_id: int) -> bool:
        with db.session() as session:
            task = session.get(TaskItem, task_id)
            if task is None:
                return False
            session.delete(task)
            session.commit()
            return True