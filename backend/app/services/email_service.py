import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    async def _send_email(
        to_email: str,
        subject: str,
        plain_text: str,
        html_content: str,
        fallback_code: str,
    ) -> None:
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            logger.warning(
                f"[DEV FALLBACK] SMTP не настроен. Код для {to_email}: {fallback_code}"
            )
            return

        message = EmailMessage()
        message["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
        message["To"] = to_email
        message["Subject"] = subject
        message.set_content(plain_text)
        message.add_alternative(html_content, subtype="html")

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=settings.SMTP_USE_TLS,
            )
            logger.info(f"Письмо «{subject}» успешно отправлено на {to_email}")
        except Exception as e:
            logger.error(f"Ошибка при отправке email на {to_email}: {e}")
            raise RuntimeError("Не удалось отправить письмо с кодом подтверждения") from e

    @staticmethod
    async def send_booking_confirmation_code(
        to_email: str,
        code: str,
        product_name: str,
        quantity: int,
    ) -> None:
        subject = f"Код подтверждения бронирования: {code}"
        plain_text = (
            f"Здравствуйте!\n\n"
            f"Вы оформили предварительное бронирование товара «{product_name}» (кол-во: {quantity} шт.).\n"
            f"Ваш код подтверждения: {code}\n\n"
            f"Код действителен в течение 15 минут. После подтверждения товар будет закреплен за вами на 24 часа."
        )
        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 12px;">
              <h2 style="color: #18181b; margin-top: 0;">Подтверждение бронирования</h2>
              <p>Здравствуйте!</p>
              <p>Вы оформили бронь в магазине «Сборка» на товар: <strong>{product_name}</strong> ({quantity} шт.).</p>
              <p>Введите этот код для подтверждения:</p>
              <div style="background-color: #fff7ed; padding: 15px; text-align: center; font-size: 28px; font-weight: bold; letter-spacing: 6px; color: #ea580c; border-radius: 8px; margin: 20px 0; border: 1px solid #fed7aa;">
                {code}
              </div>
              <p style="font-size: 13px; color: #666;">
                Код действителен <strong>15 минут</strong>. После подтверждения товар будет заморожен за вами на <strong>24 часа</strong>.
              </p>
            </div>
          </body>
        </html>
        """
        await EmailService._send_email(
            to_email=to_email,
            subject=subject,
            plain_text=plain_text,
            html_content=html_content,
            fallback_code=code,
        )

    @staticmethod
    async def send_registration_code(to_email: str, code: str) -> None:
        subject = f"Код подтверждения регистрации в «Сборке»: {code}"
        plain_text = (
            f"Добро пожаловать в магазин «Сборка»!\n\n"
            f"Ваш код подтверждения регистрации: {code}\n"
            f"Код действителен в течение 10 минут.\n\n"
            f"Если вы не регистрировались на нашем сайте, просто проигнорируйте это письмо."
        )
        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 12px;">
              <h2 style="color: #18181b; margin-top: 0;">Добро пожаловать в «Сборку»!</h2>
              <p>Для завершения регистрации введите этот 6-значный код:</p>
              <div style="background-color: #fff7ed; padding: 15px; text-align: center; font-size: 28px; font-weight: bold; letter-spacing: 6px; color: #ea580c; border-radius: 8px; margin: 20px 0; border: 1px solid #fed7aa;">
                {code}
              </div>
              <p style="font-size: 13px; color: #666;">
                Код действителен <strong>10 минут</strong>. Если вы не создавали аккаунт, просто проигнорируйте это письмо.
              </p>
            </div>
          </body>
        </html>
        """
        await EmailService._send_email(
            to_email=to_email,
            subject=subject,
            plain_text=plain_text,
            html_content=html_content,
            fallback_code=code,
        )
