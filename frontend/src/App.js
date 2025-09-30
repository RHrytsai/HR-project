import React, { useState, useEffect } from 'react';
import './App.css';

const API_BASE = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [actors, setActors] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingActor, setEditingActor] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    photo: null
  });
  const [photoPreview, setPhotoPreview] = useState(null);

  // Fetch actors
  useEffect(() => {
    fetchActors();
  }, []);

  const fetchActors = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/actors`);
      if (response.ok) {
        const data = await response.json();
        setActors(data);
      }
    } catch (error) {
      console.error('Error fetching actors:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handlePhotoChange = (e) => {
    const file = e.target.files[0];
    setFormData(prev => ({
      ...prev,
      photo: file
    }));
    
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => setPhotoPreview(e.target.result);
      reader.readAsDataURL(file);
    } else {
      setPhotoPreview(null);
    }
  };

  const openModal = (actor = null) => {
    if (actor) {
      setEditingActor(actor);
      setFormData({
        name: actor.name,
        description: actor.description,
        photo: null
      });
      setPhotoPreview(actor.photo_url ? `${API_BASE}${actor.photo_url}` : null);
    } else {
      setEditingActor(null);
      setFormData({ name: '', description: '', photo: null });
      setPhotoPreview(null);
    }
    setShowModal(true);
  };

  const closeModal = () => {
    setShowModal(false);
    setEditingActor(null);
    setFormData({ name: '', description: '', photo: null });
    setPhotoPreview(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    const formDataToSend = new FormData();
    formDataToSend.append('name', formData.name);
    formDataToSend.append('description', formData.description);
    if (formData.photo) {
      formDataToSend.append('photo', formData.photo);
    }

    try {
      const url = editingActor 
        ? `${API_BASE}/api/actors/${editingActor.id}`
        : `${API_BASE}/api/actors`;
      
      const method = editingActor ? 'PUT' : 'POST';
      
      const response = await fetch(url, {
        method,
        body: formDataToSend
      });

      if (response.ok) {
        await fetchActors();
        closeModal();
      } else {
        console.error('Error saving actor');
      }
    } catch (error) {
      console.error('Error:', error);
    }
  };

  const handleDelete = async (actorId) => {
    if (window.confirm('Вы уверены, что хотите удалить этого актёра?')) {
      try {
        const response = await fetch(`${API_BASE}/api/actors/${actorId}`, {
          method: 'DELETE'
        });
        
        if (response.ok) {
          await fetchActors();
        }
      } catch (error) {
        console.error('Error deleting actor:', error);
      }
    }
  };

  const openActorDetails = (actor) => {
    const detailsWindow = window.open('', '_blank', 'width=600,height=400');
    detailsWindow.document.write(`
      <html>
        <head>
          <title>${actor.name}</title>
          <style>
            body { 
              font-family: Arial, sans-serif; 
              padding: 20px; 
              line-height: 1.6;
            }
            .actor-details {
              max-width: 500px;
              margin: 0 auto;
            }
            .actor-photo {
              width: 200px;
              height: 200px;
              object-fit: cover;
              border-radius: 8px;
              margin-bottom: 20px;
            }
            .actor-name {
              font-size: 24px;
              font-weight: bold;
              margin-bottom: 15px;
              color: #333;
            }
            .actor-description {
              color: #666;
              line-height: 1.8;
            }
          </style>
        </head>
        <body>
          <div class="actor-details">
            ${actor.photo_url ? `<img src="${API_BASE}${actor.photo_url}" alt="${actor.name}" class="actor-photo">` : ''}
            <h1 class="actor-name">${actor.name}</h1>
            <div class="actor-description">${actor.description}</div>
          </div>
        </body>
      </html>
    `);
    detailsWindow.document.close();
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-100 flex items-center justify-center">
        <div className="text-xl">Загрузка...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-100 py-8">
      <div className="max-w-6xl mx-auto px-4">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-4">Каталог Актёров</h1>
          <button
            onClick={() => openModal()}
            className="bg-blue-500 hover:bg-blue-600 text-white px-6 py-3 rounded-lg font-medium transition duration-200"
          >
            Добавить актёра
          </button>
        </div>

        {/* Actors Grid */}
        {actors.length === 0 ? (
          <div className="text-center text-gray-600 mt-12">
            <div className="text-xl mb-4">Актёров пока нет</div>
            <div>Добавьте первого актёра в каталог</div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {actors.map((actor) => (
              <div key={actor.id} className="bg-white rounded-lg shadow-md overflow-hidden hover:shadow-lg transition duration-200">
                <div className="aspect-square bg-gray-200 relative">
                  {actor.photo_url ? (
                    <img
                      src={`${API_BASE}${actor.photo_url}`}
                      alt={actor.name}
                      className="w-full h-full object-cover cursor-pointer"
                      onClick={() => openActorDetails(actor)}
                    />
                  ) : (
                    <div 
                      className="w-full h-full flex items-center justify-center text-gray-400 cursor-pointer"
                      onClick={() => openActorDetails(actor)}
                    >
                      <span className="text-4xl">👤</span>
                    </div>
                  )}
                </div>
                <div className="p-4">
                  <h3 
                    className="font-semibold text-lg mb-2 cursor-pointer hover:text-blue-600 transition duration-200"
                    onClick={() => openActorDetails(actor)}
                  >
                    {actor.name}
                  </h3>
                  <p className="text-gray-600 text-sm mb-4 line-clamp-2">
                    {actor.description.length > 100 
                      ? `${actor.description.substring(0, 100)}...` 
                      : actor.description
                    }
                  </p>
                  <div className="flex gap-2">
                    <button
                      onClick={() => openModal(actor)}
                      className="flex-1 bg-gray-500 hover:bg-gray-600 text-white px-3 py-1 rounded text-sm transition duration-200"
                    >
                      Редактировать
                    </button>
                    <button
                      onClick={() => handleDelete(actor.id)}
                      className="flex-1 bg-red-500 hover:bg-red-600 text-white px-3 py-1 rounded text-sm transition duration-200"
                    >
                      Удалить
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Modal */}
        {showModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-lg p-6 w-full max-w-md">
              <h2 className="text-xl font-bold mb-4">
                {editingActor ? 'Редактировать актёра' : 'Добавить актёра'}
              </h2>
              
              <form onSubmit={handleSubmit}>
                <div className="mb-4">
                  <label className="block text-gray-700 text-sm font-medium mb-2">
                    Имя
                  </label>
                  <input
                    type="text"
                    name="name"
                    value={formData.name}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>

                <div className="mb-4">
                  <label className="block text-gray-700 text-sm font-medium mb-2">
                    Описание
                  </label>
                  <textarea
                    name="description"
                    value={formData.description}
                    onChange={handleInputChange}
                    rows={4}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                    required
                  />
                </div>

                <div className="mb-4">
                  <label className="block text-gray-700 text-sm font-medium mb-2">
                    Фото
                  </label>
                  <input
                    type="file"
                    accept="image/*"
                    onChange={handlePhotoChange}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  {photoPreview && (
                    <div className="mt-2">
                      <img
                        src={photoPreview}
                        alt="Preview"
                        className="w-20 h-20 object-cover rounded"
                      />
                    </div>
                  )}
                </div>

                <div className="flex gap-2">
                  <button
                    type="button"
                    onClick={closeModal}
                    className="flex-1 px-4 py-2 text-gray-700 bg-gray-200 rounded-md hover:bg-gray-300 transition duration-200"
                  >
                    Отмена
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-blue-500 text-white rounded-md hover:bg-blue-600 transition duration-200"
                  >
                    {editingActor ? 'Сохранить' : 'Добавить'}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;