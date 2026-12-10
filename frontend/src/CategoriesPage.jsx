import { useEffect, useState } from "react";
import { apiFetch } from "./api";

const JSON_HEADERS = { "Content-Type": "application/json" };

export default function CategoriesPage() {
  const [categories, setCategories] = useState([]);
  const [newName, setNewName] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editName, setEditName] = useState("");
  const [error, setError] = useState("");

  async function load() {
    setCategories(await apiFetch("/categories"));
  }

  useEffect(() => {
    apiFetch("/categories")
      .then(setCategories)
      .catch((err) => setError(err.message));
  }, []);

  async function handleAdd(event) {
    event.preventDefault();
    setError("");
    try {
      await apiFetch("/categories", {
        method: "POST",
        headers: JSON_HEADERS,
        body: JSON.stringify({ name: newName }),
      });
      setNewName("");
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  function startRename(category) {
    setEditingId(category.id);
    setEditName(category.name);
    setError("");
  }

  function cancelRename() {
    setEditingId(null);
    setEditName("");
  }

  async function saveRename(id) {
    setError("");
    try {
      await apiFetch(`/categories/${id}`, {
        method: "PATCH",
        headers: JSON_HEADERS,
        body: JSON.stringify({ name: editName }),
      });
      cancelRename();
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(category) {
    if (!window.confirm(`Delete the category "${category.name}"?`)) return;
    setError("");
    try {
      await apiFetch(`/categories/${category.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className="card">
      <h2>Categories</h2>

      <form onSubmit={handleAdd} className="inline-form">
        <input
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="New category, e.g. Chai"
          maxLength={50}
          required
        />
        <button type="submit">Add</button>
      </form>

      {error && <p className="error">{error}</p>}

      <ul className="expense-list">
        {categories.map((c) => (
          <li key={c.id}>
            {editingId === c.id ? (
              <div className="inline-form grow">
                <input
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") saveRename(c.id);
                    if (e.key === "Escape") cancelRename();
                  }}
                  maxLength={50}
                  autoFocus
                />
                <button className="small" onClick={() => saveRename(c.id)}>Save</button>
                <button className="small secondary" onClick={cancelRename}>Cancel</button>
              </div>
            ) : (
              <>
                <strong>{c.name}</strong>
                <div className="row-right">
                  <button className="icon" onClick={() => startRename(c)} aria-label="Rename category">
                    ✎
                  </button>
                  <button className="icon" onClick={() => handleDelete(c)} aria-label="Delete category">
                    ✕
                  </button>
                </div>
              </>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}