<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import clienteAxios from '@/api/axios'
import AuthLayout from '@/components/auth/AuthLayout.vue'

const route = useRoute()

const cargando = ref(true)
const estado = ref('loading') // 'loading' | 'success' | 'already_verified' | 'error'
const mensaje = ref('')
const emailReenvio = ref('')
const reenviando = ref(false)
const cooldownSegundos = ref(0)
const mensajeReenvio = ref('')
const errorReenvio = ref('')
let cooldownTimer = null

const iniciarCooldown = () => {
  if (cooldownTimer) clearInterval(cooldownTimer)
  cooldownSegundos.value = 60
  cooldownTimer = setInterval(() => {
    if (cooldownSegundos.value <= 1) {
      cooldownSegundos.value = 0
      clearInterval(cooldownTimer)
      cooldownTimer = null
    } else {
      cooldownSegundos.value -= 1
    }
  }, 1000)
}

onBeforeUnmount(() => {
  if (cooldownTimer) clearInterval(cooldownTimer)
})

onMounted(async () => {
  const token = typeof route.query.token === 'string' ? route.query.token.trim() : ''
  if (!token) {
    cargando.value = false
    estado.value = 'error'
    mensaje.value = 'El enlace de verificación no contiene un token válido.'
    return
  }

  try {
    const { data } = await clienteAxios.post('api/auth/verificar-email/', { token })
    estado.value = 'success'
    mensaje.value = data.mensaje || 'Tu correo electrónico ha sido verificado exitosamente.'
  } catch (error) {
    const code = error.response?.data?.code
    if (code === 'already_verified') {
      estado.value = 'already_verified'
      mensaje.value = error.response?.data?.error || 'Este correo electrónico ya había sido verificado anteriormente.'
    } else if (code === 'token_expired') {
      estado.value = 'error'
      mensaje.value = error.response?.data?.error || 'El enlace de verificación ha expirado. Solicita uno nuevo.'
    } else {
      estado.value = 'error'
      mensaje.value = error.response?.data?.error || 'El enlace de verificación es inválido o ya fue utilizado.'
    }
  } finally {
    cargando.value = false
  }
})

const reenviarVerificacion = async () => {
  const email = emailReenvio.value.trim()
  if (!email || reenviando.value || cooldownSegundos.value > 0) return

  reenviando.value = true
  mensajeReenvio.value = ''
  errorReenvio.value = ''

  try {
    const { data } = await clienteAxios.post('api/auth/reenviar-verificacion/', { email })
    mensajeReenvio.value = data.mensaje || 'Si el correo existe y está pendiente de verificación, recibirás un nuevo enlace.'
    iniciarCooldown()
  } catch (error) {
    if (error.response?.status === 429) {
      errorReenvio.value = 'Demasiados intentos. Espera un minuto antes de solicitar otro correo.'
    } else {
      errorReenvio.value = error.response?.data?.error || 'No fue posible enviar el enlace. Verifica el correo ingresado.'
    }
  } finally {
    reenviando.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <header class="auth-heading">
      <router-link to="/auth/login" class="back-link">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path d="m15 18-6-6 6-6" /></svg>
        Ir a iniciar sesión
      </router-link>
      <h1>Verificación de correo</h1>
      <p v-if="cargando">Estamos confirmando tu enlace de verificación…</p>
      <p v-else-if="estado === 'success'">Tu cuenta ya está activa y lista para ingresar.</p>
      <p v-else-if="estado === 'already_verified'">Tu cuenta ya se encontraba verificada.</p>
      <p v-else>No pudimos validar este enlace de verificación.</p>
    </header>

    <div v-if="cargando" class="loading-box" role="status" aria-live="polite">
      <svg class="spinner" aria-hidden="true" viewBox="0 0 24 24">
        <circle cx="12" cy="12" r="9" />
        <path d="M21 12a9 9 0 0 0-9-9" />
      </svg>
      <span>Verificando enlace…</span>
    </div>

    <div v-else-if="estado === 'success' || estado === 'already_verified'" class="status-stack">
      <div class="status-banner status-banner--ok" role="status">
        {{ mensaje }}
      </div>
      <router-link to="/auth/login" class="primary-action">
        Iniciar sesión
      </router-link>
    </div>

    <div v-else class="status-stack">
      <div class="form-alert" role="alert">
        <svg aria-hidden="true" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v6m0 4h.01" />
        </svg>
        <span>{{ mensaje }}</span>
      </div>

      <form class="auth-form" @submit.prevent="reenviarVerificacion">
        <div class="field-group">
          <label for="resend-email">Solicitar un nuevo enlace</label>
          <input
            id="resend-email"
            v-model="emailReenvio"
            type="email"
            name="email"
            autocomplete="email"
            inputmode="email"
            placeholder="tu-correo@ejemplo.com"
            required
          />
        </div>

        <div v-if="mensajeReenvio" class="status-banner status-banner--ok" role="status">
          {{ mensajeReenvio }}
        </div>
        <div v-if="errorReenvio" class="form-alert" role="alert">
          <svg aria-hidden="true" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="9" />
            <path d="M12 7v6m0 4h.01" />
          </svg>
          <span>{{ errorReenvio }}</span>
        </div>

        <button type="submit" class="primary-action" :disabled="reenviando || cooldownSegundos > 0">
          {{ reenviando ? 'Enviando…' : (cooldownSegundos > 0 ? `Reenviar en ${cooldownSegundos}s` : 'Reenviar correo de verificación') }}
        </button>
      </form>
    </div>
  </AuthLayout>
</template>

<style scoped>
.auth-heading { margin-bottom: 28px; }
.back-link { display: inline-flex; align-items: center; gap: 4px; margin-bottom: 28px; color: #47604e; font-size: .88rem; font-weight: 700; text-decoration: none; }
.back-link:hover { color: #17652d; text-decoration: underline; text-underline-offset: 4px; }
.back-link:focus-visible, .primary-action:focus-visible { border-radius: 6px; outline: 3px solid rgba(45, 141, 65, .32); outline-offset: 3px; }
.back-link svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.auth-heading h1 { margin: 0 0 10px; color: #13271a; font-size: clamp(1.9rem, 4vw, 2.5rem); font-weight: 800; line-height: 1.08; letter-spacing: -.035em; }
.auth-heading p { margin: 0; color: #5a685e; font-size: .96rem; line-height: 1.55; }
.loading-box { display: flex; align-items: center; gap: 12px; padding: 18px; border: 1px solid #d5dfd6; border-radius: 12px; background: #f8fbf9; color: #233e2a; font-weight: 650; }
.status-stack { display: grid; gap: 18px; }
.status-banner { border-radius: 12px; padding: 14px 16px; border: 1px solid #b9dfc4; background: #eef9f1; color: #14532d; font-size: .9rem; line-height: 1.5; font-weight: 600; }
.auth-form { display: grid; gap: 16px; }
.field-group { display: grid; gap: 8px; }
.field-group label { color: #233e2a; font-size: .88rem; font-weight: 750; }
.field-group input { width: 100%; min-height: 50px; border: 1px solid #cbd8ce; border-radius: 12px; background: #fbfcfb; padding: 0 14px; color: #17221a; font-size: 1rem; outline: none; transition: border-color 160ms ease, box-shadow 160ms ease, background-color 160ms ease; }
.field-group input:focus { border-color: #2d8d41; background: #fff; box-shadow: 0 0 0 4px rgba(45, 141, 65, .13); }
.primary-action { min-height: 52px; display: inline-flex; align-items: center; justify-content: center; gap: 10px; border: 0; border-radius: 12px; background: #17652d; padding: 0 20px; color: #fff; font-size: .96rem; font-weight: 800; text-decoration: none; cursor: pointer; transition: background-color 160ms ease, transform 160ms ease; }
.primary-action:hover:not(:disabled) { background: #104d22; transform: translateY(-1px); }
.primary-action:disabled { cursor: not-allowed; opacity: .7; }
.form-alert { display: flex; align-items: flex-start; gap: 10px; border: 1px solid #efc1bc; border-radius: 12px; background: #fff4f2; padding: 12px 14px; color: #8b2921; font-size: .88rem; line-height: 1.45; }
.form-alert svg { flex: 0 0 auto; width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.spinner { width: 20px; height: 20px; animation: spin 750ms linear infinite; fill: none; stroke: currentColor; stroke-width: 2.5; stroke-linecap: round; }
.spinner circle { opacity: .25; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
