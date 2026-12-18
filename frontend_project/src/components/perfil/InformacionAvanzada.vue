<template>
  <div class="space-y-6">
    <!-- ═══ AVISO HONESTO DE REGISTRO Y REVISIÓN MANUAL ═══ -->
    <div class="bg-slate-50 border border-slate-200 rounded-2xl p-5 shadow-sm">
      <div class="flex items-start gap-3">
        <div class="w-10 h-10 rounded-full bg-emerald-100 flex items-center justify-center text-emerald-700 shrink-0">
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"/>
          </svg>
        </div>
        <div>
          <h3 class="text-sm font-bold text-slate-800">Documentación Legal de la Cuenta</h3>
          <p class="text-xs text-slate-600 mt-1 leading-relaxed">
            Registro documental: ingresa tu NIT, RUT y RNT (si eres agencia). La plataforma valida el formato del documento; la verificación oficial ante RUES/RNT se realiza de forma administrativa manual (no automática). Para correcciones, contacta a soporte.
          </p>
        </div>
      </div>
    </div>

    <!-- ═══ DATOS LEGALES DEL PERFIL ═══ -->
    <form class="space-y-5" @submit.prevent="guardarDocumentos">
      <div class="flex items-center justify-between mb-2">
        <span class="text-xs font-bold text-slate-400 uppercase tracking-wider">Registro Legal en Plataforma</span>
        <span
          v-if="perfilData?.documentos_verificados_admin"
          class="text-[10px] bg-emerald-100 text-emerald-700 px-2.5 py-0.5 rounded-full font-bold uppercase"
        >
          Verificado por administración
        </span>
        <span
          v-else-if="tieneDocumentosRegistrados"
          class="text-[10px] bg-amber-100 text-amber-800 px-2.5 py-0.5 rounded-full font-bold uppercase"
        >
          Registrado · Pendiente de revisión
        </span>
      </div>

      <!-- NIT -->
      <div class="group">
        <label for="legal-nit" class="block text-sm font-medium text-slate-700 mb-1 flex items-center gap-2">
          NIT
          <span
            v-if="guardado.nit"
            :class="[
              'text-[10px] font-bold flex items-center gap-0.5',
              perfilData?.documentos_verificados_admin ? 'text-emerald-600' : 'text-amber-600'
            ]"
          >
            <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>
            {{ perfilData?.documentos_verificados_admin ? 'Verificado por administración' : 'Registrado' }}
          </span>
        </label>
        <div class="relative">
          <input
            id="legal-nit"
            v-model="form.nit"
            type="text"
            :disabled="esCampoBloqueado('nit')"
            :placeholder="esCampoBloqueado('nit') ? '' : 'Ej: 901456789-2'"
            :class="[
              'w-full rounded-lg border px-4 py-2.5 text-sm transition-all duration-300',
              esCampoBloqueado('nit')
                ? 'border-slate-200 bg-slate-100 text-slate-500 cursor-not-allowed pr-10'
                : 'border-slate-300 text-slate-800 focus:ring-2 focus:ring-emerald-500 focus:border-transparent'
            ]"
          />
          <svg v-if="esCampoBloqueado('nit')" class="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
          </svg>
        </div>
        <p v-if="fieldErrors.nit" class="mt-1 text-xs font-medium text-red-600">{{ fieldErrors.nit }}</p>
        <p v-else-if="!esCampoBloqueado('nit')" class="mt-1 text-[11px] text-slate-400">6 a 12 dígitos, con dígito de verificación opcional separado por guion.</p>
      </div>

      <!-- RNT (solo agencia) -->
      <div v-if="roleLower === 'agencia'">
        <label for="legal-rnt" class="block text-sm font-medium text-slate-700 mb-1 flex items-center gap-2">
          RNT (Registro Nacional de Turismo)
          <span
            v-if="guardado.rnt"
            :class="[
              'text-[10px] font-bold flex items-center gap-0.5',
              isRNTExpired ? 'text-amber-600' : (perfilData?.documentos_verificados_admin ? 'text-emerald-600' : 'text-amber-600')
            ]"
          >
            <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>
            {{ isRNTExpired ? 'Renovación habilitada (30+ días)' : (perfilData?.documentos_verificados_admin ? 'Verificado por administración' : 'Registrado') }}
          </span>
        </label>
        <div class="relative">
          <input
            id="legal-rnt"
            v-model="form.rnt"
            type="text"
            :disabled="esCampoBloqueado('rnt')"
            placeholder="Ej: 78452"
            :class="[
              'w-full rounded-lg border px-4 py-2.5 text-sm transition-all duration-300',
              esCampoBloqueado('rnt')
                ? 'border-slate-200 bg-slate-100 text-slate-500 cursor-not-allowed pr-10'
                : 'border-slate-300 text-slate-800 focus:ring-2 focus:ring-emerald-500 focus:border-transparent'
            ]"
          />
          <svg v-if="esCampoBloqueado('rnt')" class="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
          </svg>
        </div>
        <p v-if="fieldErrors.rnt" class="mt-1 text-xs font-medium text-red-600">{{ fieldErrors.rnt }}</p>
        <p v-else-if="!esCampoBloqueado('rnt')" class="mt-1 text-[11px] text-slate-400">Código numérico RNT de 4 a 10 dígitos.</p>
      </div>

      <!-- RUT -->
      <div class="group">
        <label for="legal-rut" class="block text-sm font-medium text-slate-700 mb-1 flex items-center gap-2">
          RUT
          <span
            v-if="guardado.rut"
            :class="[
              'text-[10px] font-bold flex items-center gap-0.5',
              perfilData?.documentos_verificados_admin ? 'text-emerald-600' : 'text-amber-600'
            ]"
          >
            <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>
            {{ perfilData?.documentos_verificados_admin ? 'Verificado por administración' : 'Registrado' }}
          </span>
        </label>
        <div class="relative">
          <input
            id="legal-rut"
            v-model="form.rut"
            type="text"
            :disabled="esCampoBloqueado('rut')"
            :placeholder="esCampoBloqueado('rut') ? '' : 'Ej: 800456123-4'"
            :class="[
              'w-full rounded-lg border px-4 py-2.5 text-sm transition-all duration-300',
              esCampoBloqueado('rut')
                ? 'border-slate-200 bg-slate-100 text-slate-500 cursor-not-allowed pr-10'
                : 'border-slate-300 text-slate-800 focus:ring-2 focus:ring-emerald-500 focus:border-transparent'
            ]"
          />
          <svg v-if="esCampoBloqueado('rut')" class="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
          </svg>
        </div>
        <p v-if="fieldErrors.rut" class="mt-1 text-xs font-medium text-red-600">{{ fieldErrors.rut }}</p>
        <p v-else-if="!esCampoBloqueado('rut')" class="mt-1 text-[11px] text-slate-400">6 a 12 dígitos, con dígito de verificación opcional separado por guion.</p>
      </div>

      <!-- Alertas de Estado -->
      <transition name="fade">
        <div
          v-if="statusMsg"
          role="alert"
          :class="[
            'p-3 rounded-lg text-xs font-medium flex items-center gap-2 border',
            statusType === 'success' ? 'bg-emerald-50 border-emerald-200 text-emerald-700' : 'bg-red-50 border-red-200 text-red-700'
          ]"
        >
          <svg v-if="statusType === 'success'" class="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" /></svg>
          <svg v-else class="w-4 h-4 shrink-0" fill="currentColor" viewBox="0 0 20 20"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" /></svg>
          <span>{{ statusMsg }}</span>
        </div>
      </transition>

      <div v-if="hayCamposEditables" class="pt-2">
        <button
          type="submit"
          :disabled="isLoading"
          class="w-full sm:w-auto px-6 py-2.5 bg-slate-900 hover:bg-slate-800 text-white text-xs font-bold rounded-xl transition-all duration-200 disabled:opacity-50 flex items-center justify-center gap-2"
        >
          <svg v-if="isLoading" class="w-4 h-4 animate-spin" fill="none" viewBox="0 0 24 24"><circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"/><path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"/></svg>
          {{ isLoading ? 'Guardando documentación...' : 'Guardar documentación legal' }}
        </button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import clienteAxios from '@/api/axios.js'

const emit = defineEmits(['update:perfilData'])

const props = defineProps({
  perfilData: {
    type: Object,
    default: () => ({})
  },
  rol: {
    type: String,
    default: ''
  }
})

const roleLower = computed(() => (props.rol || '').toLowerCase())

const isLoading = ref(false)
const statusMsg = ref('')
const statusType = ref('success')

const form = reactive({
  nit: '',
  rnt: '',
  rut: ''
})

const guardado = reactive({
  nit: false,
  rnt: false,
  rut: false
})

const fieldErrors = reactive({
  nit: '',
  rnt: '',
  rut: ''
})

watch(
  () => props.perfilData,
  (val) => {
    const data = val || {}
    form.nit = (data.nit || '').trim()
    form.rnt = (data.rnt || '').trim()
    form.rut = (data.rut || '').trim()
    guardado.nit = Boolean(form.nit)
    guardado.rnt = Boolean(form.rnt)
    guardado.rut = Boolean(form.rut)
  },
  { immediate: true, deep: true }
)

// Calcular si el RNT ha vencido para renovación (30 días)
const isRNTExpired = computed(() => {
  const joinDate = props.perfilData?.rnt_registrado_at || props.perfilData?.date_joined
  if (!joinDate) return false
  const startTime = new Date(joinDate).getTime()
  if (Number.isNaN(startTime)) return false
  return (Date.now() - startTime) > 2592000000 // 30 días
})

const esCampoBloqueado = (campo) => {
  if (campo === 'rnt') {
    return guardado.rnt && !isRNTExpired.value
  }
  return Boolean(guardado[campo])
}

const tieneDocumentosRegistrados = computed(() =>
  guardado.nit || guardado.rut || (roleLower.value === 'agencia' && guardado.rnt)
)

const hayCamposEditables = computed(() => {
  if (!esCampoBloqueado('nit') || !esCampoBloqueado('rut')) return true
  if (roleLower.value === 'agencia' && !esCampoBloqueado('rnt')) return true
  return false
})

const NIT_RUT_REGEX = /^\d{6,12}(-\d)?$/
const RNT_REGEX = /^\d{4,10}$/

async function guardarDocumentos() {
  if (isLoading.value) return
  statusMsg.value = ''
  fieldErrors.nit = ''
  fieldErrors.rnt = ''
  fieldErrors.rut = ''

  const payload = {}
  let valido = true

  if (!esCampoBloqueado('nit')) {
    const nitVal = form.nit.trim()
    if (nitVal) {
      if (!NIT_RUT_REGEX.test(nitVal)) {
        fieldErrors.nit = 'Ingresa un NIT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
        valido = false
      } else {
        payload.nit = nitVal
      }
    }
  }

  if (roleLower.value === 'agencia' && !esCampoBloqueado('rnt')) {
    const rntVal = form.rnt.trim()
    if (rntVal) {
      if (!RNT_REGEX.test(rntVal)) {
        fieldErrors.rnt = 'Ingresa un RNT válido (4 a 10 dígitos numéricos).'
        valido = false
      } else {
        payload.rnt = rntVal
      }
    }
  }

  if (!esCampoBloqueado('rut')) {
    const rutVal = form.rut.trim()
    if (rutVal) {
      if (!NIT_RUT_REGEX.test(rutVal)) {
        fieldErrors.rut = 'Ingresa un RUT válido (6 a 12 dígitos, con dígito de verificación opcional separado por guion).'
        valido = false
      } else {
        payload.rut = rutVal
      }
    }
  }

  if (!valido) {
    statusType.value = 'error'
    statusMsg.value = 'Revisa el formato de los documentos antes de guardar.'
    return
  }

  if (Object.keys(payload).length === 0) {
    statusType.value = 'error'
    statusMsg.value = 'Ingresa al menos un documento nuevo para guardar.'
    return
  }

  isLoading.value = true
  try {
    const { data } = await clienteAxios.patch('api/perfil/', payload)
    const nuevoPerfil = { ...props.perfilData, ...data }
    emit('update:perfilData', nuevoPerfil)

    if (data.nit) guardado.nit = true
    if (data.rnt) guardado.rnt = true
    if (data.rut) guardado.rut = true

    statusType.value = 'success'
    statusMsg.value = 'Documentación legal registrada correctamente. La revisión administrativa se realiza manualmente.'
  } catch (error) {
    const data = error.response?.data
    if (data?.nit?.[0]) fieldErrors.nit = data.nit[0]
    if (data?.rnt?.[0]) fieldErrors.rnt = data.rnt[0]
    if (data?.rut?.[0]) fieldErrors.rut = data.rut[0]
    statusType.value = 'error'
    statusMsg.value = data?.mensaje || data?.error || data?.detail || 'No se pudo guardar la documentación legal.'
  } finally {
    isLoading.value = false
  }
}
</script>

<style scoped>
.fade-enter-active, .fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.fade-enter-from, .fade-leave-to {
  opacity: 0;
  transform: translateY(-5px);
}
</style>
