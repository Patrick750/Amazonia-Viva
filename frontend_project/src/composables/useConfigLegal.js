import { reactive } from 'vue'
import clienteAxios from '@/api/axios'

const DEFAULT_POLITICA_CANCELACION = {
  tours: [
    { min_dias: 30, max_dias: null, porcentaje: 100, etiqueta: '30 o más días antes: Reembolso del 100%' },
    { min_dias: 15, max_dias: 29, porcentaje: 80, etiqueta: '15 a 29 días antes: Reembolso del 80%' },
    { min_dias: 7, max_dias: 14, porcentaje: 40, etiqueta: '7 a 14 días antes: Reembolso del 40%' },
    { min_dias: 0, max_dias: 6, porcentaje: 0, etiqueta: 'Menos de 7 días (0 a 6 días): Sin reembolso' },
  ],
  productos: {
    cancelacion_gratuita_estado: 'Pendiente de Empaque',
    nota_en_ruta: 'Una vez enviado (Enviado, En Tránsito o Llegó), espera la entrega para solicitar devolución.',
    retracto_dias_habiles: 5,
  },
  pedidos_pendientes_minutos: 30,
  requiere_conciliacion: true,
}

const configLegal = reactive({
  razon_social: (import.meta.env.VITE_CORPORATE_LEGAL_NAME || 'Amazonia Viva').trim() || 'Amazonia Viva',
  nit: (import.meta.env.VITE_CORPORATE_NIT || '').trim(),
  rnt: (import.meta.env.VITE_CORPORATE_RNT || '').trim(),
  correo_soporte: (import.meta.env.VITE_SUPPORT_EMAIL || '').trim(),
  correo_privacidad: (import.meta.env.VITE_PRIVACY_EMAIL || import.meta.env.VITE_SUPPORT_EMAIL || '').trim(),
  telefono_soporte: (import.meta.env.VITE_SUPPORT_PHONE || '').trim(),
  ciudad: (import.meta.env.VITE_CORPORATE_CITY || 'Leticia, Amazonas - Colombia').trim() || 'Leticia, Amazonas - Colombia',
  politica_cancelacion: DEFAULT_POLITICA_CANCELACION,
})

let cargado = false
let promesaCarga = null

export function useConfigLegal() {
  const cargarConfigLegal = async () => {
    if (cargado) return configLegal
    if (promesaCarga) return promesaCarga

    promesaCarga = clienteAxios
      .get('api/config/legal/')
      .then(({ data }) => {
        if (!data || typeof data !== 'object') return configLegal
        if (data.razon_social) configLegal.razon_social = data.razon_social
        if (typeof data.nit === 'string') configLegal.nit = data.nit.trim()
        if (typeof data.rnt === 'string') configLegal.rnt = data.rnt.trim()
        if (typeof data.correo_soporte === 'string') configLegal.correo_soporte = data.correo_soporte.trim()
        if (typeof data.correo_privacidad === 'string') configLegal.correo_privacidad = data.correo_privacidad.trim()
        if (typeof data.telefono_soporte === 'string') configLegal.telefono_soporte = data.telefono_soporte.trim()
        if (data.ciudad) configLegal.ciudad = data.ciudad
        if (data.politica_cancelacion) configLegal.politica_cancelacion = data.politica_cancelacion
        cargado = true
        return configLegal
      })
      .catch(() => configLegal)
      .finally(() => {
        promesaCarga = null
      })

    return promesaCarga
  }

  return {
    configLegal,
    cargarConfigLegal,
  }
}
