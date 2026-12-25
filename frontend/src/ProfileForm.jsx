import { useState } from 'react'

const CITIES = ['Bengaluru', 'Mumbai', 'Delhi', 'Hyderabad', 'Chennai', 'Pune']

export default function ProfileForm({ initial = {}, withAccount, label, onSubmit }) {
  const [f, setF] = useState({
    email: '', password: '', diet: initial.diet || 'veg', city: initial.city || CITIES[0],
    allergens: (initial.allergens || []).join(', '), budget: initial.budget || '', address: initial.address || '',
  })
  const field = (name, props = {}) => (
    <input {...props} value={f[name]} onChange={(e) => setF({ ...f, [name]: e.target.value })} />
  )
  const select = (name, options) => (
    <select value={f[name]} onChange={(e) => setF({ ...f, [name]: e.target.value })}>
      {options.map((o) => <option key={o}>{o}</option>)}
    </select>
  )
  const submit = (e) => {
    e.preventDefault()
    const { email, password, ...profile } = f
    const body = { ...profile, allergens: f.allergens.split(','), budget: f.budget ? Number(f.budget) : null }
    onSubmit(withAccount ? { ...body, email, password } : body)
  }
  return (
    <form onSubmit={submit}>
      {withAccount && <>
        <label>Email {field('email', { type: 'email', required: true })}</label>
        <label>Password (8+ characters) {field('password', { type: 'password', required: true, minLength: 8 })}</label>
      </>}
      <label>Diet {select('diet', ['veg', 'jain', 'eggetarian', 'nonveg'])}</label>
      <label>City {select('city', CITIES)}</label>
      <label>Allergens (comma separated) {field('allergens', { placeholder: 'peanut, dairy' })}</label>
      <label>Default budget (₹) {field('budget', { type: 'number', min: 1 })}</label>
      <label>Address {field('address')}</label>
      <button>{label}</button>
    </form>
  )
}
