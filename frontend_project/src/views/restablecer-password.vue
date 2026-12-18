<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import clienteAxios from '@/api/axios'
import AuthLayout from '@/components/auth/AuthLayout.vue'

const route = useRoute()

const uid = computed(() => (typeof route.query.uid === 'string' ? route.query.uid.trim() : ''))
const token = computed(() => (typeof route.query.token === 'string' ? route.query.token.trim() : ''))
const enlaceValido = computed(() => Boolean(uid.value && token.value))

const newPassword = ref('')
const confirmPassword = ref('')
const mostrarPassword = ref(false)
const mostrarConfirm = ref(false)
const cargando = ref(false)
const exito = ref(false)
const tokenInvalido = ref(false)
const errorMsg = ref('')

const restablecer = async () => {
  if (cargando.value || !enlaceValido.value) return
  errorMsg.value = ''
  tokenInvalido.value = false

  if (newPassword.value.length < 8) {
    errorMsg.value = 'La nueva contraseña debe tener al menos 8 caracteres.'
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    errorMsg.value = 'Las contraseñas no coinciden.'
    return
  }

  cargando.value = true
  try {
    await clienteAxios.post('api/auth/password-reset/confirm/', {
      uid: uid.value,
      token: token.value,
      new_password: newPassword.value,
      confirm_password: confirmPassword.value,
    })
    exito.value = true
  } catch (error) {
    const data = error.response?.data
    if (error.response?.status === 429) {
      errorMsg.value = 'Demasiados intentos. Espera un minuto e inténtalo de nuevo.'
    } else if (data?.code === 'token_invalid') {
      tokenInvalido.value = true
      errorMsg.value = data.error || 'El enlace de recuperación es inválido o ha expirado.'
    } else if (Array.isArray(data?.new_password)) {
      errorMsg.value = data.new_password.join(' ')
    } else if (Array.isArray(data?.confirm_password)) {
      errorMsg.value = data.confirm_password.join(' ')
    } else {
      errorMsg.value = data?.error || data?.mensaje || 'No se pudo restablecer la contraseña. Verifica los datos e inténtalo de nuevo.'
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
      <h1>Restablecer contraseña</h1>
      <p v-if="!enlaceValido">El enlace de recuperación está incompleto o es inválido.</p>
      <p v-else-if="exito">Tu contraseña ha sido actualizada correctamente.</p>
      <p v-else>Define una nueva contraseña segura para tu cuenta.</p>
    </header>

    <div v-if="!enlaceValido" class="status-stack">
      <div class="form-alert" role="alert">
        <svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M12 7v6m0 4h.01" /></svg>
        <span>Faltan parámetros de verificación en el enlace. Solicita uno nuevo para continuar.</span>
      </div>
      <router-link to="/auth/recuperar-password" class="primary-action">
        Solicitar nuevo enlace
      </router-link>
    </div>

    <div v-else-if="exito" class="status-stack">
      <div class="status-banner" role="status">
        Contraseña restablecida exitosamente. Ya puedes iniciar sesión con tu nueva contraseña.
      </div>
      <router-link to="/auth/login" class="primary-action">
        Iniciar sesión
      </router-link>
    </div>

    <template v-else>
      <div v-if="errorMsg" id="reset-error" class="form-alert" role="alert" aria-live="polite">
        <svg aria-hidden="true" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" /><path d="M12 7v6m0 4h.01" /></svg>
        <div class="form-alert__body">
          <span>{{ errorMsg }}</span>
          <router-link v-if="tokenInvalido" to="/auth/recuperar-password" class="inline-reset-link">
            Solicitar un nuevo enlace de recuperación
          </router-link>
        </div>
      </div>

      <form class="auth-form" @submit.prevent="restablecer">
        <div class="field-group">
          <label for="new-password">Nueva contraseña</label>
          <div class="password-field">
            <input
              id="new-password"
              v-model="newPassword"
              :type="mostrarPassword ? 'text' : 'password'"
              name="new-password"
              autocomplete="new-password"
              placeholder="Mínimo 8 caracteres"
              minlength="8"
              :aria-describedby="errorMsg ? 'reset-error' : undefined"
              required
            />
            <button
              type="button"
              class="password-toggle"
              :aria-label="mostrarPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'"
              :aria-pressed="mostrarPassword"
              @click="mostrarPassword = !mostrarPassword"
            >
              {{ mostrarPassword ? 'Ocultar' : 'Mostrar' }}
            </button>
          </div>
        </div>

        <div class="field-group">
          <label for="confirm-new-password">Confirmar nueva contraseña</label>
          <div class="password-field">
            <input
              id="confirm-new-password"
              v-model="confirmPassword"
              :type="mostrarConfirm ? 'text' : 'password'"
              name="confirm-password"
              autocomplete="new-password"
              placeholder="Repite la nueva contraseña"
              minlength="8"
              :aria-describedby="errorMsg ? 'reset-error' : undefined"
              required
            />
            <button
              type="button"
              class="password-toggle"
              :aria-label="mostrarConfirm ? 'Ocultar confirmación' : 'Mostrar confirmación'"
              :aria-pressed="mostrarConfirm"
              @click="mostrarConfirm = !mostrarConfirm"
            >
              {{ mostrarConfirm ? 'Ocultar' : 'Mostrar' }}
            </button>
          </div>
        </div>

        <button type="submit" class="primary-action" :disabled="cargando">
          <svg v-if="cargando" class="spinner" aria-hidden="true" viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="9" />
            <path d="M21 12a9 9 0 0 0-9-9" />
          </svg>
          {{ cargando ? 'Guardando contraseña…' : 'Guardar nueva contraseña' }}
        </button>
      </form>
    </template>
  </AuthLayout>
</template>

<style scoped>
.auth-heading { margin-bottom: 30px; }
.back-link { display: inline-flex; align-items: center; gap: 4px; margin-bottom: 30px; color: #47604e; font-size: .88rem; font-weight: 700; text-decoration: none; }
.back-link:hover { color: #17652d; text-decoration: underline; text-underline-offset: 4px; }
.back-link:focus-visible, .primary-action:focus-visible, .password-toggle:focus-visible { border-radius: 6px; outline: 3px solid rgba(45, 141, 65, .32); outline-offset: 3px; }
.back-link svg { width: 18px; height: 18px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.auth-heading h1 { margin: 0 0 10px; color: #13271a; font-size: clamp(1.9rem, 4vw, 2.5rem); font-weight: 800; line-height: 1.08; letter-spacing: -.035em; }
.auth-heading p { margin: 0; color: #5a685e; font-size: .96rem; line-height: 1.6; }
.auth-form, .status-stack { display: grid; gap: 20px; }
.status-banner { border: 1px solid #b9dfc4; border-radius: 12px; background: #eef9f1; padding: 14px 16px; color: #14532d; font-size: .9rem; line-height: 1.55; font-weight: 600; }
.field-group { display: grid; gap: 8px; }
.field-group label { color: #233e2a; font-size: .88rem; font-weight: 750; }
.field-group input { width: 100%; min-height: 50px; border: 1px solid #cbd8ce; border-radius: 12px; background: #fbfcfb; padding: 0 14px; color: #17221a; font-size: 1rem; outline: none; transition: border-color 160ms ease, box-shadow 160ms ease, background-color 160ms ease; }
.field-group input:focus { border-color: #2d8d41; background: #fff; box-shadow: 0 0 0 4px rgba(45, 141, 65, .13); }
.password-field { position: relative; }
.password-field input { padding-right: 84px; }
.password-toggle { position: absolute; top: 50%; right: 7px; min-height: 36px; transform: translateY(-50%); border: 0; border-radius: 8px; background: transparent; padding: 0 9px; color: #246a35; font-size: .78rem; font-weight: 800; cursor: pointer; }
.password-toggle:hover { background: #edf6ef; }
.primary-action { min-height: 52px; display: inline-flex; align-items: center; justify-content: center; gap: 10px; border: 0; border-radius: 12px; background: #17652d; padding: 0 20px; color: #fff; font-size: .96rem; font-weight: 800; text-decoration: none; cursor: pointer; transition: background-color 160ms ease, transform 160ms ease; }
.primary-action:hover:not(:disabled) { background: #104d22; transform: translateY(-1px); }
.primary-action:disabled { cursor: wait; opacity: .72; }
.spinner { width: 20px; height: 20px; animation: spin 750ms linear infinite; fill: none; stroke: currentColor; stroke-width: 2.5; stroke-linecap: round; }
.spinner circle { opacity: .25; }
.form-alert { display: flex; align-items: flex-start; gap: 10px; margin-bottom: 20px; border: 1px solid #efc1bc; border-radius: 12px; background: #fff4f2; padding: 12px 14px; color: #8b2921; font-size: .88rem; line-height: 1.45; }
.form-alert svg { flex: 0 0 auto; width: 20px; height: 20px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; margin-top: 2px; }
.form-alert__body { display: grid; gap: 6px; }
.inline-reset-link { color: #17652d; font-weight: 800; text-decoration: underline; text-underline-offset: 3px; }
@keyframes spin { to { transform: rotate(360deg); } }
</style>
