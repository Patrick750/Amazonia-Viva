<script setup>
import { ref } from 'vue'
import clienteAxios from '@/api/axios'
import AuthLayout from '@/components/auth/AuthLayout.vue'

const email = ref('')
const cargando = ref(false)
const enviado = ref(false)
const mensaje = ref('')
const errorMsg = ref('')

const solicitarRecuperacion = async () => {
  if (cargando.value) return
  const correo = email.value.trim()
  if (!correo) return

  cargando.value = true
  errorMsg.value = ''

  try {
    const { data } = await clienteAxios.post('api/auth/password-reset/', { email: correo })
    enviado.value = true
    mensaje.value = data.mensaje || 'Si existe una cuenta asociada a ese correo, recibirás las instrucciones para restablecer tu contraseña.'
  } catch (error) {
    if (error.response?.status === 429) {
      errorMsg.value = 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'
    } else if (error.response?.data?.email?.[0]) {
      errorMsg.value = error.response.data.email[0]
    } else {
      errorMsg.value = error.response?.data?.error || 'No pudimos procesar la solicitud. Revisa el correo e inténtalo nuevamente.'
    }
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <AuthLayout>
    <header class="auth-heading">
      <router-link to="/auth/login" class="back-link">
        <svg aria-hidden="true" viewBox="0 0 24 24"><path d="m15 18-6-6 6-6" /></svg>
        Volver a iniciar sesión
      </router-link>
      <h1>Recuperar contraseña</h1>
      <p>Ingresa tu correo electrónico y te enviaremos un enlace para restablecer tu contraseña.</p>
    </header>

    <div v-if="enviado" class="status-stack">
      <div class="status-banner" role="status">
        {{ mensaje }}
      </div>
      <router-link to="/auth/login" class="primary-action">
        Volver a iniciar sesión
      </router-link>
    </div>

    <template v-else>
      <div v-if="errorMsg" id="reset-req-error" class="form-alert" role="alert" aria-live="polite">
        <svg aria-hidden="true" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v6m0 4h.01" />
        </svg>
        <span>{{ errorMsg }}</span>
      </div>

      <form class="auth-form" @submit.prevent="solicitarRecuperacion">
        <div class="field-group">
          <label for="recovery-email">Correo electrónico</label>
          <input
            id="recovery-email"
            v-model="email"
            type="email"
            name="email"
            autocomplete="email"
            inputmode="email"
            placeholder="nombre@correo.com"
            :aria-describedby="errorMsg ? 'reset-req-error' : undefined"
            required
          />
        </div>

        <button type="submit" class="primary-action" :disabled="cargando">
          <svg v-if="cargando" class="spinner" aria-hidden="true" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="9" />
            <path d="M21 12a9 9 0 0 0-9-9" />
          </svg>
          {{ cargando ? 'Enviando enlace…' : 'Enviar enlace de recuperación' }}
        </button>
      </form>
    </template>

    <p class="auth-switch">
      ¿Recordaste tu contraseña?
      <router-link to="/auth/login">Iniciar sesión</router-link>
    </p>
  </AuthLayout>
</template>

<style scoped>
.auth-heading { margin-bottom: 30px; }
.back-link { display: inline-flex; align-items: center; gap: 4px; margin-bottom: 30px; color: #47604e; font-size: .88rem; font-weight: 700; text-decoration: none; }
.back-link:hover { color: #17652d; text-decoration: underline; text-underline-offset: 4px; }
.back-link:focus-visible, .auth-switch a:focus-visible, .primary-action:focus-visible { border-radius: 6px; outline: 3px solid rgba(45, 141, 65, .32); outline-offset: 3px; }
.back-link svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.auth-heading h1 { margin: 0 0 10px; color: #13271a; font-size: clamp(1.9rem, 4vw, 2.5rem); font-weight: 800; line-height: 1.08; letter-spacing: -.035em; }
.auth-heading p { margin: 0; color: #5a685e; font-size: .96rem; line-height: 1.6; }
.auth-form, .status-stack { display: grid; gap: 20px; }
.status-banner { border: 1px solid #b9dfc4; border-radius: 12px; background: #eef9f1; padding: 14px 16px; color: #14532d; font-size: .9rem; line-height: 1.55; font-weight: 600; }
.field-group { display: grid; gap: 8px; }
.field-group label { color: #233e2a; font-size: .88rem; font-weight: 750; }
.field-group input { width: 100%; min-height: 50px; border: 1px solid #cbd8ce; border-radius: 12px; background: #fbfcfb; padding: 0 14px; color: #17221a; font-size: 1rem; outline: none; transition: border-color 160ms ease, box-shadow 160ms ease, background-color 160ms ease; }
.field-group input:focus { border-color: #2d8d41; background: #fff; box-shadow: 0 0 0 4px rgba(45, 141, 65, .13); }
.primary-action { min-height: 52px; display: inline-flex; align-items: center; justify-content: center; gap: 10px; border: 0; border-radius: 12px; background: #17652d; padding: 0 20px; color: #fff; font-size: .96rem; font-weight: 800; text-decoration: none; cursor: pointer; transition: background-color 160ms ease, transform 160ms ease; }
.primary-action:hover:not(:disabled) { background: #104d22; transform: translateY(-1px); }
.primary-action:disabled { cursor: wait; opacity: .72; }
.spinner { width: 20px; height: 20px; animation: spin 750ms linear infinite; fill: none; stroke: currentColor; stroke-width: 2.5; stroke-linecap: round; }
.spinner circle { opacity: .25; }
.form-alert { display: flex; align-items: flex-start; gap: 10px; margin-bottom: 20px; border: 1px solid #efc1bc; border-radius: 12px; background: #fff4f2; padding: 12px 14px; color: #8b2921; font-size: .88rem; line-height: 1.45; }
.form-alert svg { flex: 0 0 auto; width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.auth-switch { margin: 28px 0 0; color: #5a685e; font-size: .9rem; text-align: center; }
.auth-switch a { margin-left: 4px; color: #17652d; font-weight: 800; text-decoration: none; }
.auth-switch a:hover { text-decoration: underline; text-underline-offset: 4px; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
