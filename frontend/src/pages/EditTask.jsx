import { useEffect, useState } from 'react'
import { NavLink, useNavigate, useParams } from 'react-router-dom'
import { Save } from 'lucide-react'
import api from '../services/api'
import { Shell } from '../App'

export default function EditTask() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [task, setTask] = useState(null)
  const [users, setUsers] = useState([])
  const [saving, setSaving] = useState(false)
  useEffect(() => {
    Promise.all([api.get(`/tasks/${id}`), api.get('/users')]).then(([t, u]) => {
      setTask(t.data)
      setUsers(u.data.filter(person => person.role === 'hr'))
    }).catch(() => navigate('/tasks'))
  }, [id, navigate])
  if (!task) return <div className="loader">Loading task…</div>
  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setSaving(true)
    try {
      const deadline = form.get('deadline')
      await api.put(`/tasks/${id}`, {
        title: form.get('title'),
        description: form.get('description'),
        priority: form.get('priority'),
        status: task.status,
        progress: task.progress,
        deadline: deadline ? new Date(`${deadline}T23:59:00`).toISOString() : null,
        assignee_id: Number(form.get('assignee_id')),
      })
      navigate(`/tasks/${id}`)
    } catch (error) {
      alert(error.response?.data?.detail || 'Unable to update task')
    } finally {
      setSaving(false)
    }
  }
  return <Shell title="Edit task" subtitle="Update the task details and assignment.">
    <form className="panel form-card" onSubmit={submit}>
      <div className="field"><label>Task title</label><input name="title" defaultValue={task.title} required /></div>
      <div className="field"><label>Description</label><textarea name="description" rows="4" defaultValue={task.description} /></div>
      <div className="field-grid">
        <div className="field"><label>Assign to</label><select name="assignee_id" defaultValue={task.assignee_id}>{users.map(person => <option key={person.id} value={person.id}>{person.name} · Virtual HR</option>)}</select></div>
        <div className="field"><label>Priority</label><select name="priority" defaultValue={task.priority}><option>Low</option><option>Medium</option><option>High</option></select></div>
        <div className="field"><label>Due date</label><input type="date" name="deadline" defaultValue={task.deadline ? new Date(task.deadline).toISOString().slice(0, 10) : ''} /></div>
      </div>
      <div className="form-actions"><NavLink className="secondary" to={`/tasks/${id}`}>Cancel</NavLink><button className="primary" disabled={saving}><Save size={16}/>{saving ? 'Saving…' : 'Save changes'}</button></div>
    </form>
  </Shell>
}
