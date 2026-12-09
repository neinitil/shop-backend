import logging
from email.message import EmailMessage

import aiosmtplib

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    @staticmethod
    async def send_booking_confirmation_code(
        to_email: str,
        code: str,
        product_name: str,
        quantity: int,
    ) -> None:
        if not settings.SMTP_USER or not settings.SMTP_PASSWORD:
            logger.warning(
                f"[DEV FALLBACK] SMTP не настроен. Код подтверждения для {to_email}: {code}"
            )
            return

        message = EmailMessage()
        message["From"] = settings.SMTP_FROM_EMAIL or settings.SMTP_USER
        message["To"] = to_email
        message["Subject"] = f"Код подтверждения бронирования: {code}"

        plain_text = (
            f"Здравствуйте!\n\n"
            f"Вы оформили предварительное бронирование товара «{product_name}» (кол-во: {quantity} шт.).\n"
            f"Ваш код подтверждения: {code}\n\n"
            f"Код действителен в течение 15 минут. После подтверждения товар будет закреплен за вами на 24 часа."
        )
        message.set_content(plain_text)

        html_content = f"""
        <html>
          <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6;">
            <div style="max-width: 500px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 8px;">
              <h2 style="color: #2c3e50; margin-top: 0;">Подтверждение бронирования</h2>
              <p>Здравствуйте!</p>
              <p>Вы оформили бронь на товар: <strong>{product_name}</strong> ({quantity} шт.).</p>
              <p>Введите этот код для подтверждения:</p>
              <div style="background-color: #f4f6f8; padding: 15px; text-align: center; font-size: 28px; font-weight: bold; letter-spacing: 6px; color: #1a73e8; border-radius: 6px; margin: 20px 0;">
                {code}
              </div>
              <p style="font-size: 13px; color: #666;">
                ⏳ Код действителен <strong>15 минут</strong>. После подтверждения товар будет заморожен за вами на <strong>24 часа</strong>.
              </p>
            </div>
          </body>
        </html>
        """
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
            logger.info(f"Письмо с кодом подтверждения успешно отправлено на {to_email}")
        except Exception as e:
            logger.error(f"Ошибка при отправке email на {to_email}: {e}")
            raise RuntimeError("Не удалось отправить письмо с кодом подтверждения") from e
