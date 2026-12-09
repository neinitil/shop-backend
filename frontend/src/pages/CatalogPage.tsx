import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Clock, MapPin, Package, Phone, Search, Send, ShoppingBag } from 'lucide-react';
import { apiClient } from '../api/client';
import { BookingModal } from '../components/BookingModal';
import { useAuth } from '../context/AuthContext';
import type { Category, Product, ProductListResponse, StoreInfo } from '../types';

export const CatalogPage: React.FC = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [storeInfo, setStoreInfo] = useState<StoreInfo | null>(null);
  const [selectedCategory, setSelectedCategory] = useState<number | null>(null);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [bookingProduct, setBookingProduct] = useState<Product | null>(null);

  const { user } = useAuth();
  const navigate = useNavigate();

  const fetchProducts = async () => {
    setLoading(true);
    try {
      const params: Record<string, string | number> = { limit: 50, offset: 0 };
      if (selectedCategory) params.category_id = selectedCategory;
      if (search.trim()) params.search = search.trim();

      const res = await apiClient.get<ProductListResponse>('/catalog/products', { params });
      setProducts(res.data.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    apiClient.get<Category[]>('/catalog/categories').then((res) => setCategories(res.data));
    apiClient
      .get<StoreInfo>('/store-info')
      .then((res) => setStoreInfo(res.data))
      .catch(() => setStoreInfo(null));
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchProducts();
    }, 250);
    return () => clearTimeout(timer);
  }, [selectedCategory, search]);

  const handleBookClick = (product: Product) => {
    if (!user) {
      navigate('/auth');
      return;
    }
    setBookingProduct(product);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* Баннер магазина из /store-info */}
      {storeInfo && (
        <div className="relative overflow-hidden bg-zinc-950 rounded-3xl p-6 sm:p-8 text-white mb-8 border border-zinc-800 shadow-lg">
          {/* Декоративное оранжевое свечение в стиле логотипа */}
          <div className="absolute -right-24 -top-24 w-80 h-80 bg-orange-600/20 rounded-full blur-3xl pointer-events-none" />

          <div className="relative flex flex-col lg:flex-row lg:items-center justify-between gap-6">
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-orange-500/15 border border-orange-500/30 text-orange-400 text-xs font-semibold mb-3">
                <span className="w-2 h-2 rounded-full bg-orange-500 animate-pulse" />
                <span>Онлайн-бронирование без предоплаты</span>
              </div>
              <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight text-white">
                {storeInfo.name}
              </h1>
              {storeInfo.about && (
                <p className="text-zinc-300 text-sm sm:text-base mt-2.5 leading-relaxed">
                  {storeInfo.about}
                </p>
              )}
            </div>

            <div className="flex flex-col gap-3 lg:w-[500px] shrink-0 bg-zinc-900/90 border border-zinc-800 p-5 rounded-2xl text-xs sm:text-sm">
              <div className="flex items-start gap-2.5 text-zinc-200">
                <MapPin className="w-4 h-4 text-orange-500 shrink-0 mt-0.5" />
                <span>{storeInfo.address}</span>
              </div>

              <div className="flex items-center gap-2.5 text-zinc-200">
                <Phone className="w-4 h-4 text-orange-500 shrink-0" />
                <span className="font-semibold text-white">{storeInfo.phone}</span>
              </div>

              <div className="flex items-start gap-2.5 text-zinc-400 pt-2.5 border-t border-zinc-800/80">
                <Clock className="w-4 h-4 text-orange-500 shrink-0 mt-0.5" />
                <span>{storeInfo.working_hours}</span>
              </div>

              {storeInfo.telegram_url && (() => {
                const match = storeInfo.telegram_url.match(/https?:\/\/\S+/);
                const cleanUsername = storeInfo.telegram_url
                  .trim()
                  .replace(/^@/, '')
                  .replace(/^t\.me\//, '');
                const href = match ? match[0] : 'https://t.me' + cleanUsername;

                return (
                  <a
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-1 w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-sky-500 hover:bg-sky-400 text-white text-sm font-semibold rounded-xl transition shadow-sm"
                  >
                    <Send className="w-4 h-4 shrink-0" />
                    <span>Написать в Telegram</span>
                  </a>
                );
              })()}
            </div>
          </div>
        </div>
      )}


      {/* Фильтры и поиск */}
      <div className="flex flex-col md:flex-row gap-4 justify-between items-start md:items-center mb-6">
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setSelectedCategory(null)}
            className={`px-4 py-2 rounded-xl text-sm font-medium transition cursor-pointer ${
              selectedCategory === null
                ? 'bg-orange-600 text-white'
                : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
            }`}
          >
            Все товары
          </button>
          {categories.map((cat) => (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`px-4 py-2 rounded-xl text-sm font-medium transition cursor-pointer ${
                selectedCategory === cat.id
                  ? 'bg-orange-600 text-white'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50'
              }`}
            >
              {cat.name}
            </button>
          ))}
        </div>

        <div className="relative w-full md:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Поиск по каталогу..."
            className="w-full pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm focus:ring-2 focus:ring-orange-500 outline-none"
          />
        </div>
      </div>

      {/* Сетка товаров */}
      {loading ? (
        <div className="text-center py-20 text-slate-400">Загрузка каталога...</div>
      ) : products.length === 0 ? (
        <div className="text-center py-20 bg-white rounded-2xl border border-slate-200">
          <Package className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <p className="text-slate-500 font-medium">Товары не найдены</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {products.map((product) => (
            <div
              key={product.id}
              className="bg-white rounded-2xl border border-slate-200 overflow-hidden flex flex-col hover:shadow-md transition"
            >
              <div className="h-48 bg-slate-100 flex items-center justify-center overflow-hidden">
                {product.image_url ? (
                  <img
                    src={product.image_url}
                    alt={product.name}
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <Package className="w-12 h-12 text-slate-300" />
                )}
              </div>

              <div className="p-5 flex-1 flex flex-col">
                <span className="text-xs font-medium text-orange-600 mb-1">
                  {product.category.name}
                </span>
                <h3 className="font-bold text-slate-900 text-lg leading-snug mb-2">
                  {product.name}
                </h3>
                <p className="text-sm text-slate-500 line-clamp-2 mb-4 flex-1">
                  {product.description || 'Описание отсутствует'}
                </p>

                <div className="pt-4 border-t border-slate-100 flex items-center justify-between">
                  <div>
                    <div className="text-lg font-bold text-slate-900">{product.price} ₽</div>
                    <div className="text-xs text-slate-500">
                      {product.stock_quantity > 0
                        ? `В наличии: ${product.stock_quantity} шт.`
                        : 'Нет в наличии'}
                    </div>
                  </div>

                  <button
                    onClick={() => handleBookClick(product)}
                    disabled={product.stock_quantity === 0}
                    className="flex items-center gap-1.5 px-3.5 py-2 bg-orange-600 hover:bg-orange-700 disabled:bg-slate-200 disabled:text-slate-400 text-white text-sm font-medium rounded-xl transition cursor-pointer"
                  >
                    <ShoppingBag className="w-4 h-4" />
                    <span>Бронь</span>
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {bookingProduct && (
        <BookingModal
          product={bookingProduct}
          onClose={() => setBookingProduct(null)}
          onSuccess={fetchProducts}
        />
      )}
    </div>
  );
};
