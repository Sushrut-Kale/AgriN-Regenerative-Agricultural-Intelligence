const fieldListKey = 'agrin_owned_fields'

export function getSavedFields() {
  try {
    return JSON.parse(localStorage.getItem(fieldListKey) || '[]')
  } catch {
    return []
  }
}

export function rememberField(field) {
  const fields = getSavedFields().filter(item => item.field_id !== field.field_id)
  localStorage.setItem(fieldListKey, JSON.stringify([...fields, field]))
}
