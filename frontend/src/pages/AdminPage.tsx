import React, { useEffect, useState } from 'react';
import { CheckCircle2, FolderPlus, PackagePlus, Pencil, ShieldCheck, Trash2, XCircle } from 'lucide-react';
import { apiClient, getErrorMessage } from '../api/client';
import { EditProductModal } from '../components/EditProductModal';
import type { Booking, Category, Product, ProductListResponse } from '../types';

export const AdminPage: React.FC = () => {
  const [categories, setCategories] = useState<Category[]>([]);
  const [bookings, setBookings] = useState<Booking[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [editingProduct, setEditingProduct] = useState<Product | null>(null);
  const [message, setMessage] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);

  // Форма категории
  const [catName, setCatName] = useState('');
  const [catSlug, setCatSlug] = useState('');

  // Форма товара
  const [prodName, setProdName] = useState('');
  const [prodDesc, setProdDesc] = useState('');
  const [prodPrice, setProdPrice] = useState('');
  const [prodStock, setProdStock] = useState('10');
  const [prodImage, setProdImage] = useState('');
  const [prodCatId, setProdCatId] = useState<number>(0);

  const loadData = async () => {
    const [catRes, prodRes, bookRes] = await Promise.all([
      apiClient.get<Category[]>('/catalog/categories'),
      apiClient.get<ProductListResponse>('/catalog/products', { params: { limit: 100 } }),
      apiClient.get<Booking[]>('/bookings/admin/all'),
    ]);
    setCategories(catRes.data);
    setProducts(prodRes.data.items);
    setBookings(bookRes.data);
    if (catRes.data.length > 0 && prodCatId === 0) {
      setProdCatId(catRes.data[0].id);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreateCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    try {
      await apiClient.post('/catalog/categories', { name: catName, slug: catSlug });
      setCatName('');
      setCatSlug('');
      setMessage({ type: 'ok', text: 'Категория создана!' });
      await loadData();
    } catch (err) {
      setMessage({ type: 'err', text: getErrorMessage(err) });
    }
  };

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    try {
      await apiClient.post('/catalog/products', {
        name: prodName,
        description: prodDesc || null,
        price: prodPrice,
        stock_quantity: Number(prodStock),
        image_url: prodImage || null,
        category_id: prodCatId,
        is_active: true,
      });
      setProdName('');
      setProdDesc('');
      setProdPrice('');
      setProdImage('');
      setMessage({ type: 'ok', text: 'Товар добавлен в каталог!' });
      await loadData();
    } catch (err) {
      setMessage({ type: 'err', text: getErrorMessage(err) });
    }
  };

  const handleBookingAction = async (bookingId: number, action: 'complete' | 'cancel') => {
    setMessage(null);
    try {
      await apiClient.post(`/bookings/admin/${bookingId}/${action}`);
      setMessage({
        type: 'ok',
        text: action === 'complete' ? `Бронь #${bookingId} выдана` : `Бронь #${bookingId} отменена`,
      });
      await loadData();
    } catch (err) {
      setMessage({ type: 'err', text: getErrorMessage(err) });
    }
  };

  const handleDeleteProduct = async (productId: number) => {
    setMessage(null);
    try {
      await apiClient.delete(`/catalog/products/${productId}`);
      setMessage({ type: 'ok', text: `Товар #${productId} удален` });
      await loadData();
    } catch (err) {
      setMessage({ type: 'err', text: getErrorMessage(err) });
    }
  };
  const handleDeleteCategory = async (categoryId: number) => {
    setMessage(null);
    try {
      await apiClient.delete(`/catalog/categories/${categoryId}`);
      setMessage({ type: 'ok', text: `Категория #${categoryId} удалена` });
      if (prodCatId === categoryId) {
        setProdCatId(0);
      }
      await loadData();
    } catch (err) {
      setMessage({ type: 'err', text: getErrorMessage(err) });
    }
  };
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h1 className="text-2xl font-bold text-slate-900 mb-6 flex items-center gap-2">
        <ShieldCheck className="w-6 h-6 text-amber-600" />
        <span>Панель администратора</span>
      </h1>

      {message && (
        <div
          className={`mb-6 p-4 rounded-xl text-sm border ${
            message.type === 'ok'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-red-50 border-red-200 text-red-700'
          }`}
        >
          {message.text}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-10">
        {/* Создание категории */}
        <form
          onSubmit={handleCreateCategory}
          className="bg-white p-6 rounded-2xl border border-slate-200 space-y-4"
        >
          <h2 className="font-bold text-slate-900 flex items-center gap-2">
            <FolderPlus className="w-5 h-5 text-orange-600" />
            <span>Добавить категорию</span>
          </h2>
          <input
            type="text"
            required
            placeholder="Название (например: Смартфоны)"
            value={catName}
            onChange={(e) => setCatName(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
          />
          <input
            type="text"
            required
            pattern="[a-z0-9-]+"
            placeholder="Slug (например: smartphones)"
            value={catSlug}
            onChange={(e) => setCatSlug(e.target.value.toLowerCase())}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
          />
          <button
            type="submit"
            className="px-4 py-2 bg-orange-600 hover:bg-orange-700 text-white text-sm font-medium rounded-lg transition cursor-pointer"
          >
            Создать категорию
          </button>
                    {categories.length > 0 && (
            <div className="pt-4 border-t border-slate-100">
              <div className="text-xs font-medium text-slate-400 uppercase mb-2">
                Существующие категории
              </div>
              <div className="flex flex-wrap gap-2">
                {categories.map((c) => (
                  <span
                    key={c.id}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-slate-100 text-slate-700 text-xs font-medium"
                  >
                    <span>{c.name}</span>
                    <button
                      type="button"
                      onClick={() => handleDeleteCategory(c.id)}
                      title="Удалить категорию"
                      className="text-slate-400 hover:text-red-600 transition cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </span>
                ))}
              </div>
            </div>
          )}
        </form>

        {/* Создание товара */}
        <form
          onSubmit={handleCreateProduct}
          className="bg-white p-6 rounded-2xl border border-slate-200 space-y-3"
        >
          <h2 className="font-bold text-slate-900 flex items-center gap-2">
            <PackagePlus className="w-5 h-5 text-orange-600" />
            <span>Добавить товар</span>
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              required
              placeholder="Название товара"
              value={prodName}
              onChange={(e) => setProdName(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
            />
            <select
              value={prodCatId}
              onChange={(e) => setProdCatId(Number(e.target.value))}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
            >
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </select>
            <input
              type="number"
              step="0.01"
              min="1"
              required
              placeholder="Цена (₽)"
              value={prodPrice}
              onChange={(e) => setProdPrice(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
            />
            <input
              type="number"
              min="0"
              required
              placeholder="Остаток на складе"
              value={prodStock}
              onChange={(e) => setProdStock(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
            />
          </div>
          <input
            type="url"
            placeholder="URL картинки (необязательно)"
            value={prodImage}
            onChange={(e) => setProdImage(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
          />
          <textarea
            placeholder="Описание товара"
            rows={2}
            value={prodDesc}
            onChange={(e) => setProdDesc(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm outline-none focus:ring-2 focus:ring-orange-500"
          />
          <button
            type="submit"
            disabled={categories.length === 0}
            className="px-4 py-2 bg-orange-600 hover:bg-orange-700 disabled:bg-slate-300 text-white text-sm font-medium rounded-lg transition cursor-pointer"
          >
            Добавить товар
          </button>
        </form>
      </div>

      {/* Управление бронями клиентов */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <div className="p-5 border-b border-slate-200 font-bold text-slate-900">
          Все бронирования клиентов ({bookings.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
              <tr>
                <th className="px-5 py-3">ID</th>
                <th className="px-5 py-3">Товар</th>
                <th className="px-5 py-3">Кол-во</th>
                <th className="px-5 py-3">Статус</th>
                <th className="px-5 py-3 text-right">Действия</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {bookings.map((b) => (
                <tr key={b.id}>
                  <td className="px-5 py-3.5 font-mono text-slate-500">#{b.id}</td>
                  <td className="px-5 py-3.5 font-medium text-slate-900">{b.product.name}</td>
                  <td className="px-5 py-3.5">{b.quantity} шт.</td>
                  <td className="px-5 py-3.5">{b.status}</td>
                                    <td className="px-5 py-3.5 text-right space-x-2">
                    {b.status === 'confirmed' && (
                      <button
                        onClick={() => handleBookingAction(b.id, 'complete')}
                        className="inline-flex items-center gap-1 px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium rounded-lg cursor-pointer"
                      >
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        <span>Выдать</span>
                      </button>
                    )}
                    {(b.status === 'pending_confirmation' || b.status === 'confirmed') && (
                      <button
                        onClick={() => handleBookingAction(b.id, 'cancel')}
                        className="inline-flex items-center gap-1 px-3 py-1 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-medium rounded-lg cursor-pointer"
                      >
                        <XCircle className="w-3.5 h-3.5" />
                        <span>Отменить</span>
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Управление товарами */}
      <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden mt-8">
        <div className="p-5 border-b border-slate-200 font-bold text-slate-900">
          Товары в каталоге ({products.length})
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
              <tr>
                <th className="px-5 py-3">ID</th>
                <th className="px-5 py-3">Название</th>
                <th className="px-5 py-3">Категория</th>
                <th className="px-5 py-3">Цена</th>
                <th className="px-5 py-3">Остаток</th>
                <th className="px-5 py-3 text-right">Действия</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {products.map((p) => (
                <tr key={p.id}>
                  <td className="px-5 py-3.5 font-mono text-slate-500">#{p.id}</td>
                  <td className="px-5 py-3.5 font-medium text-slate-900">{p.name}</td>
                  <td className="px-5 py-3.5 text-slate-500">{p.category.name}</td>
                  <td className="px-5 py-3.5">{p.price} ₽</td>
                  <td className="px-5 py-3.5">{p.stock_quantity} шт.</td>
                  <td className="px-5 py-3.5 text-right space-x-2">
                    <button
                      onClick={() => setEditingProduct(p)}
                      className="inline-flex items-center gap-1 px-3 py-1 bg-orange-50 hover:bg-orange-100 text-orange-700 text-xs font-medium rounded-lg cursor-pointer"
                    >
                      <Pencil className="w-3.5 h-3.5" />
                      <span>Изменить</span>
                    </button>
                    <button
                      onClick={() => handleDeleteProduct(p.id)}
                      className="inline-flex items-center gap-1 px-3 py-1 bg-red-50 hover:bg-red-100 text-red-700 text-xs font-medium rounded-lg cursor-pointer"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                      <span>Удалить</span>
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {editingProduct && (
        <EditProductModal
          product={editingProduct}
          categories={categories}
          onClose={() => setEditingProduct(null)}
          onSaved={() => {
            setMessage({ type: 'ok', text: 'Товар успешно обновлен!' });
            loadData();
          }}
        />
      )}
    </div>
  );
};
