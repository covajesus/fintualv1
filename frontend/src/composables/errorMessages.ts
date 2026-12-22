/** Spanish, user-facing messages for the backend's stable error codes. */
const MESSAGES: Record<string, string> = {
  NETWORK_ERROR: 'No se pudo conectar con el servidor. Verifica que el backend esté corriendo.',
  PORTFOLIO_NOT_FOUND: 'El portafolio no existe.',
  ALLOCATION_NOT_DEFINED: 'Primero debes definir la asignación (tu perfil de inversión).',
  INVALID_ALLOCATION: 'La asignación no es válida: los porcentajes deben sumar 100%.',
  INVALID_SYMBOL: 'Uno de los símbolos no es válido.',
  INVALID_AMOUNT: 'El monto no es válido: debe ser mayor que cero y en la moneda del portafolio.',
  INVALID_QUANTITY: 'La cantidad no es válida para este portafolio.',
  MIXED_CURRENCY: 'La moneda no coincide con la del portafolio.',
  UNSUPPORTED_CURRENCY: 'Moneda no soportada. Usa USD, EUR o GBP.',
  PRICE_UNAVAILABLE: 'No hay precio disponible para uno de los activos. Intenta más tarde.',
  STALE_PRICE: 'Los precios están desactualizados. Intenta nuevamente en unos minutos.',
  INVALID_PRICE: 'El proveedor entregó un precio inválido. No se calculó ningún plan.',
  INVALID_PRICE_SNAPSHOT: 'El proveedor entregó datos de precio inconsistentes.',
  INVALID_PORTFOLIO: 'Los datos del portafolio no son válidos.',
  VALIDATION_ERROR: 'Revisa los datos ingresados.',
  INTERNAL_ERROR: 'Ocurrió un error inesperado. Intenta nuevamente.',
}

export function messageForError(code: string, detail: string): string {
  const message = MESSAGES[code] ?? 'Ocurrió un error inesperado.'
  return code === 'VALIDATION_ERROR' && detail ? `${message} (${detail})` : message
}
