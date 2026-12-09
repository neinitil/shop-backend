import React, { useState } from 'react';
import { CheckCircle2, Clock, MailCheck, X } from 'lucide-react';
import { apiClient, getErrorMessage } from '../api/client';
import type { Booking, Product } from '../types';

interface BookingModalProps {
  product: Product;
  onClose: () => void;
  onSuccess: () => void;
}

export const BookingModal: React.FC<BookingModalProps> = ({ product, onClose, onSuccess }) => {
  const [quantity, setQuantity] = useState(1);
  const [booking, setBooking] = useState<Booking | null>(null);
  const [code, setCode] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleCreateBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiClient.post<Booking>('/bookings', {
        product_id: product.id,
        quantity,
      });
      setBooking(res.data);
      onSuccess(); // Обновляем остатки в каталоге
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const handleConfirmCode = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!booking) return;
    setError(null);
    setLoading(true);
    try {
      await apiClient.post(`/bookings/${booking.id}/confirm`, { code });
      setConfirmed(true);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl relative">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 text-slate-400 hover:text-slate-600 cursor-pointer"
        >
          <X className="w-5 h-5" />
        </button>

        {!booking && (
          <form onSubmit={handleCreateBooking}>
            <h2 className="text-xl font-bold text-slate-900 mb-1">Бронирование товара</h2>
            <p className="text-sm text-slate-500 mb-4">{product.name}</p>

            {error && (
              <div className="mb-4 p-3 rounded-lg bg-red-50 text-sm text-red-700 border border-red-200">
                {error}
              </div>
            )}

            <div className="bg-slate-50 p-4 rounded-xl mb-4 flex justify-between items-center">
              <div>
                <div className="text-xs text-slate-500">Цена за шт.</div>
                <div className="font-bold text-slate-900">{product.price} ₽</div>
              </div>
              <div>
                <div className="text-xs text-slate-500">Доступно</div>
                <div className="font-medium text-emerald-600">{product.stock_quantity} шт.</div>
              </div>
            </div>

            <div className="mb-5">
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Количество (шт.)
              </label>
              <input
                type="number"
                min={1}
                max={product.stock_quantity}
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
                required
                className="w-full px-3 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-orange-500 outline-none"
              />
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-500 mb-5 bg-amber-50 p-3 rounded-lg border border-amber-100">
              <Clock className="w-4 h-4 text-amber-600 shrink-0" />
              <span>Товар зарезервируется на 15 минут. Мы отправим 6-значный код на ваш email.</span>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 bg-orange-600 hover:bg-orange-700 disabled:bg-orange-400 text-white font-medium rounded-lg transition cursor-pointer"
            >
              {loading ? 'Оформляем...' : 'Получить код подтверждения'}
            </button>
          </form>
        )}

        {booking && !confirmed && (
          <form onSubmit={handleConfirmCode}>
            <div className="w-12 h-12 bg-orange-50 text-orange-600 rounded-xl flex items-center justify-center mb-3">
              <MailCheck className="w-6 h-6" />
            </div>
            <h2 className="text-xl font-bold text-slate-900 mb-1">Введите код из письма</h2>
            <p className="text-sm text-slate-500 mb-4">
              Бронь #{booking.id} создана. Подтвердите её в течение 15 минут, чтобы закрепить товар на 24 часа.
            </p>

            {error && (
              <div className="mb-4 p-3 rounded-lg bg-red-50 text-sm text-red-700 border border-red-200">
                {error}
              </div>
            )}

            <input
              type="text"
              maxLength={6}
              pattern="\d{6}"
              required
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
              placeholder="000000"
              className="w-full text-center text-2xl tracking-[0.5em] font-bold py-3 border border-slate-300 rounded-xl mb-5 focus:ring-2 focus:ring-orange-500 outline-none"
            />

            <button
              type="submit"
              disabled={loading || code.length !== 6}
              className="w-full py-2.5 bg-orange-600 hover:bg-orange-700 disabled:bg-slate-300 text-white font-medium rounded-lg transition cursor-pointer"
            >
              {loading ? 'Проверяем...' : 'Подтвердить бронь'}
            </button>
          </form>
        )}

        {confirmed && (
          <div className="text-center py-4">
            <CheckCircle2 className="w-14 h-14 text-emerald-500 mx-auto mb-3" />
            <h2 className="text-xl font-bold text-slate-900 mb-2">Бронь подтверждена!</h2>
            <p className="text-sm text-slate-600 mb-6">
              Товар заморожен за вами на <strong>24 часа</strong>. Вы можете отслеживать статус в разделе «Мои брони».
            </p>
            <button
              onClick={onClose}
              className="w-full py-2.5 bg-slate-900 hover:bg-slate-800 text-white font-medium rounded-lg transition cursor-pointer"
            >
              Отлично
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
