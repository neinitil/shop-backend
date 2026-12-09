import React, { useEffect, useState } from 'react';
import { Calendar, CheckCircle, Clock, XCircle } from 'lucide-react';
import { apiClient, getErrorMessage } from '../api/client';
import type { Booking, BookingStatus } from '../types';

const STATUS_CONFIG: Record<BookingStatus, { label: string; badge: string }> = {
  pending_confirmation: {
    label: 'Ожидает кода (15 мин)',
    badge: 'bg-amber-100 text-amber-800',
  },
  confirmed: {
    label: 'Подтверждена (24 ч)',
    badge: 'bg-emerald-100 text-emerald-800',
  },
  completed: {
    label: 'Выкуплена',
    badge: 'bg-orange-100 text-orange-800',
  },
  expired: {
    label: 'Истекла',
    badge: 'bg-slate-100 text-slate-600',
  },
  cancelled: {
    label: 'Отменена',
    badge: 'bg-red-100 text-red-700',
  },
};

export const MyBookingsPage: React.FC = () => {
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [loading, setLoading] = useState(true);
  const [codes, setCodes] = useState<Record<number, string>>({});
  const [actionLoading, setActionLoading] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchBookings = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get<Booking[]>('/bookings/my');
      setBookings(res.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBookings();
  }, []);

  const handleConfirm = async (bookingId: number) => {
    const code = codes[bookingId];
    if (!code || code.length !== 6) return;

    setError(null);
    setActionLoading(bookingId);
    try {
      await apiClient.post(`/bookings/${bookingId}/confirm`, { code });
      await fetchBookings();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setActionLoading(null);
    }
  };

  const handleCancel = async (bookingId: number) => {
    setError(null);
    setActionLoading(bookingId);
    try {
      await apiClient.post(`/bookings/${bookingId}/cancel`);
      await fetchBookings();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setActionLoading(null);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-slate-900 mb-6 flex items-center gap-2">
        <Calendar className="w-6 h-6 text-orange-600" />
        <span>Мои бронирования</span>
      </h1>

      {error && (
        <div className="mb-4 p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="text-center py-12 text-slate-400">Загрузка списка броней...</div>
      ) : bookings.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-12 text-center text-slate-500">
          У вас пока нет ни одной брони.
        </div>
      ) : (
        <div className="space-y-4">
          {bookings.map((b) => {
            const statusInfo = STATUS_CONFIG[b.status];
            const canCancel = b.status === 'pending_confirmation' || b.status === 'confirmed';

            return (
              <div
                key={b.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div>
                  <div className="flex items-center gap-2.5 mb-1">
                    <span className="text-xs font-mono text-slate-400">#{b.id}</span>
                    <span className={`text-xs font-medium px-2.5 py-0.5 rounded-full ${statusInfo.badge}`}>
                      {statusInfo.label}
                    </span>
                  </div>
                  <h3 className="font-bold text-slate-900 text-lg">{b.product.name}</h3>
                  <div className="text-sm text-slate-600 mt-1">
                    Количество: <strong>{b.quantity} шт.</strong> • Сумма:{' '}
                    <strong>{(Number(b.product.price) * b.quantity).toFixed(2)} ₽</strong>
                  </div>
                  <div className="text-xs text-slate-400 mt-1 flex items-center gap-1">
                    <Clock className="w-3.5 h-3.5" />
                    <span>Актуально до: {new Date(b.expires_at).toLocaleString('ru-RU')}</span>
                  </div>
                </div>

                <div className="flex flex-col sm:items-end gap-2">
                  {b.status === 'pending_confirmation' && (
                    <div className="flex items-center gap-2">
                      <input
                        type="text"
                        maxLength={6}
                        placeholder="Код (6 цифр)"
                        value={codes[b.id] || ''}
                        onChange={(e) =>
                          setCodes({ ...codes, [b.id]: e.target.value.replace(/\D/g, '') })
                        }
                        className="w-32 px-3 py-1.5 text-sm border border-slate-300 rounded-lg focus:ring-2 focus:ring-orange-500 outline-none"
                      />
                      <button
                        onClick={() => handleConfirm(b.id)}
                        disabled={actionLoading === b.id || (codes[b.id]?.length || 0) !== 6}
                        className="flex items-center gap-1 px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white text-sm font-medium rounded-lg transition cursor-pointer"
                      >
                        <CheckCircle className="w-4 h-4" />
                        <span>ОК</span>
                      </button>
                    </div>
                  )}

                  {canCancel && (
                    <button
                      onClick={() => handleCancel(b.id)}
                      disabled={actionLoading === b.id}
                      className="flex items-center gap-1 text-xs text-red-600 hover:text-red-700 font-medium px-2.5 py-1.5 rounded-lg hover:bg-red-50 transition cursor-pointer"
                    >
                      <XCircle className="w-3.5 h-3.5" />
                      <span>Отменить бронь</span>
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
