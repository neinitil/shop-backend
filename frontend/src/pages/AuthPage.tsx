import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, Lock, Mail, MailCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getErrorMessage } from '../api/client';

export const AuthPage: React.FC = () => {
  const [isLogin, setIsLogin] = useState(true);
  const [awaitingCode, setAwaitingCode] = useState(false);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [code, setCode] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const { login, register, verifyEmail } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);

    try {
      if (isLogin) {
        await login(email, password);
        navigate('/');
      } else if (!awaitingCode) {
        await register(email, password);
        setAwaitingCode(true);
      } else {
        await verifyEmail(email, code);
        navigate('/');
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[80vh] flex items-center justify-center px-4">
      <div className="max-w-md w-full bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
        <div className="flex flex-col items-center mb-6">
          <img
            src="/logo.png"
            alt="Сборка"
            className="w-16 h-16 rounded-2xl mb-3 shadow-md object-cover"
          />
          <h1 className="text-2xl font-bold text-slate-900">
            {awaitingCode ? 'Подтверждение почты' : isLogin ? 'Вход в аккаунт' : 'Регистрация'}
          </h1>
          <p className="text-sm text-slate-500 mt-1 text-center">
            {awaitingCode
              ? `Мы отправили 6-значный код на ${email}`
              : isLogin
              ? 'Войдите, чтобы бронировать товары в магазине «Сборка»'
              : 'Создайте аккаунт за 10 секунд'}
          </p>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {!awaitingCode ? (
            <>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Email</label>
                <div className="relative">
                  <Mail className="w-5 h-5 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="w-full pl-10 pr-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-orange-500 outline-none"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Пароль</label>
                <div className="relative">
                  <Lock className="w-5 h-5 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="password"
                    required
                    minLength={8}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Минимум 8 символов"
                    className="w-full pl-10 pr-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-orange-500 focus:border-orange-500 outline-none"
                  />
                </div>
              </div>
            </>
          ) : (
            <div>
              <div className="flex items-center justify-center gap-2 text-orange-600 text-xs font-medium mb-3">
                <MailCheck className="w-4 h-4" />
                <span>Код действителен 10 минут</span>
              </div>
              <input
                type="text"
                maxLength={6}
                pattern="\d{6}"
                required
                value={code}
                onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))}
                placeholder="000000"
                className="w-full text-center text-2xl tracking-[0.5em] font-bold py-3 border border-slate-300 rounded-xl focus:ring-2 focus:ring-orange-500 outline-none"
              />
            </div>
          )}

          <button
            type="submit"
            disabled={submitting || (awaitingCode && code.length !== 6)}
            className="w-full py-2.5 px-4 bg-orange-600 hover:bg-orange-500 disabled:bg-slate-300 text-white font-semibold rounded-lg transition cursor-pointer"
          >
            {submitting
              ? 'Подождите...'
              : awaitingCode
              ? 'Подтвердить и войти'
              : isLogin
              ? 'Войти'
              : 'Получить код'}
          </button>
        </form>

        <div className="mt-6 text-center text-sm text-slate-600">
          {awaitingCode ? (
            <button
              type="button"
              onClick={() => {
                setAwaitingCode(false);
                setCode('');
                setError(null);
              }}
              className="inline-flex items-center gap-1 text-slate-500 hover:text-orange-600 font-medium cursor-pointer"
            >
              <ArrowLeft className="w-4 h-4" />
              <span>Изменить email</span>
            </button>
          ) : (
            <>
              {isLogin ? 'Еще нет аккаунта?' : 'Уже зарегистрированы?'}{' '}
              <button
                type="button"
                onClick={() => {
                  setIsLogin(!isLogin);
                  setError(null);
                }}
                className="text-orange-600 font-medium hover:underline cursor-pointer"
              >
                {isLogin ? 'Зарегистрироваться' : 'Войти'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
