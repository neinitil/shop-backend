import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { CalendarCheck, LogOut, ShieldCheck, User as UserIcon } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  return (
    <header className="bg-zinc-950 text-white border-b border-zinc-800 sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-3 font-extrabold text-xl tracking-tight group">
          <img
            src="/logo.png"
            alt="Логотип Сборка"
            className="w-10 h-10 rounded-xl object-cover border border-orange-500/40 group-hover:scale-105 transition"
          />
          <span className="text-white">
            СБОР<span className="text-orange-500">КА</span>
          </span>
        </Link>

        <nav className="flex items-center gap-5">
          <Link to="/" className="text-sm font-medium text-zinc-300 hover:text-orange-400 transition">
            Каталог
          </Link>

          {user ? (
            <>
              <Link
                to="/bookings"
                className="flex items-center gap-1.5 text-sm font-medium text-zinc-300 hover:text-orange-400 transition"
              >
                <CalendarCheck className="w-4 h-4 text-orange-500" />
                <span>Мои брони</span>
              </Link>

              {user.is_admin && (
                <Link
                  to="/admin"
                  className="flex items-center gap-1.5 text-sm font-medium text-orange-400 hover:text-orange-300 transition"
                >
                  <ShieldCheck className="w-4 h-4" />
                  <span>Админка</span>
                </Link>
              )}

              <div className="h-5 w-px bg-zinc-800 mx-1" />

              <span className="hidden sm:flex items-center gap-1.5 text-xs text-zinc-400">
                <UserIcon className="w-3.5 h-3.5 text-orange-500" />
                {user.email}
              </span>

              <button
                onClick={handleLogout}
                title="Выйти"
                className="p-2 text-zinc-400 hover:text-red-400 rounded-lg hover:bg-zinc-900 transition cursor-pointer"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="px-4 py-2 bg-orange-600 hover:bg-orange-500 text-white text-sm font-semibold rounded-xl transition"
            >
              Войти
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
};