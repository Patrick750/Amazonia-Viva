<script setup>
import { computed, onMounted } from 'vue'
import { useConfigLegal } from '@/composables/useConfigLegal'

const { configLegal, cargarConfigLegal } = useConfigLegal()

onMounted(() => {
  cargarConfigLegal()
})

const correoContactoPrivacidad = computed(() => configLegal.correo_privacidad || configLegal.correo_soporte || '')
</script>

<template>
  <div class="min-h-screen bg-[#08150d] text-white px-5 py-8 sm:px-8 lg:px-12">
    <main class="mx-auto max-w-5xl">
      <button
        type="button"
        @click="$router.back()"
        class="mb-8 inline-flex min-h-11 items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 text-sm font-semibold text-white/70 transition hover:border-emerald-400/40 hover:text-white focus:outline-none focus:ring-2 focus:ring-emerald-400"
      >
        <span aria-hidden="true">←</span> Volver
      </button>

      <header class="relative overflow-hidden rounded-[2rem] border border-emerald-300/20 bg-gradient-to-br from-emerald-700 to-[#12351f] p-7 shadow-2xl sm:p-10">
        <div class="max-w-3xl">
          <p class="mb-3 text-xs font-bold uppercase tracking-[0.18em] text-emerald-100/75">Ley 1581 de 2012 · Decreto 1377 de 2013</p>
          <h1 class="text-3xl font-black tracking-tight sm:text-5xl">Política de Privacidad y Tratamiento de Datos</h1>
          <p class="mt-4 text-base leading-7 text-emerald-50/85">
            Conoce cómo {{ configLegal.razon_social }} recolecta, almacena, utiliza, protege y te permite ejercer tus derechos sobre tus datos personales.
          </p>
        </div>
      </header>

      <div class="mt-8 space-y-6 pb-12">
        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">1. Responsable del Tratamiento</h2>
          <ul class="mt-4 space-y-2 text-sm leading-7 text-white/75">
            <li><strong>Razón social:</strong> {{ configLegal.razon_social }}</li>
            <li v-if="configLegal.nit"><strong>NIT:</strong> {{ configLegal.nit }}</li>
            <li><strong>Domicilio:</strong> {{ configLegal.ciudad }}</li>
            <li v-if="correoContactoPrivacidad">
              <strong>Canal de protección de datos:</strong>
              <a :href="`mailto:${correoContactoPrivacidad}`" class="ml-1 font-bold text-emerald-300 underline">{{ correoContactoPrivacidad }}</a>
            </li>
          </ul>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">2. Categorías de Datos Recolectados</h2>
          <ul class="mt-4 space-y-2.5 text-sm leading-7 text-white/75">
            <li><strong>Datos de registro e identificación:</strong> nombre, apellidos, correo electrónico, teléfono, fecha de nacimiento y documento de identidad (para turistas) o razón social, NIT, RUT y RNT (para agencias y proveedores).</li>
            <li><strong>Manifiesto de expedicionarios:</strong> nombres, documento, edad y novedades médicas o alimentarias informadas voluntariamente para la seguridad del recorrido.</li>
            <li><strong>Datos de envío y facturación:</strong> nombre de destinatario, teléfono y dirección de entrega para pedidos con productos físicos.</li>
            <li><strong>Datos bancarios y fiscales de liquidación:</strong> información bancaria o de billetera suministrada por agencias y proveedores para tramitar retiros.</li>
            <li><strong>Ubicación en recorridos (GPS):</strong> únicamente cuando el usuario activa voluntariamente la función de recorrido en vivo el día de la actividad (con vigencia temporal / TTL de 5 minutos para posición en vivo).</li>
            <li><strong>Referencias de transacción Wompi:</strong> identificadores de pago y estado reportado por la pasarela. Nunca almacenamos datos completos de tarjetas de crédito o débito.</li>
          </ul>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">3. Finalidades del Tratamiento</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Tratamos tus datos exclusivamente para: (i) gestionar tu registro, verificación de cuenta y autenticación segura; (ii) procesar reservas turísticas, compras de productos, envíos y notificaciones operativas; (iii) entregar a las agencias operadoras el manifiesto de pasajeros requerido para la ejecución y seguridad del tour; (iv) prevenir fraudes, controlar límites de intentos y auditar operaciones financieras; y (v) dar cumplimiento a obligaciones legales, tributarias y turísticas en Colombia.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">4. Derechos de los Titulares (ARCO · Art. 8 Ley 1581 de 2012)</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">Como titular de datos personales tienes derecho a:</p>
          <ul class="mt-3 space-y-2 text-sm leading-7 text-white/75">
            <li><strong>Acceso y consulta:</strong> conocer, actualizar y rectificar tus datos personales frente al responsable.</li>
            <li><strong>Prueba de autorización:</strong> solicitar prueba de la autorización otorgada al momento del registro.</li>
            <li><strong>Supresión y revocatoria:</strong> solicitar la supresión del dato o revocar la autorización cuando no exista deber legal o contractual que impida su eliminación.</li>
            <li><strong>Reclamo ante la SIC:</strong> presentar quejas ante la <strong>Superintendencia de Industria y Comercio (SIC)</strong> por presuntas infracciones a la Ley 1581 de 2012, una vez agotado el trámite de consulta o reclamo ante el responsable.</li>
          </ul>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">5. Canales y Plazos Legales de Atención (Arts. 14 y 15 Ley 1581)</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Las solicitudes pueden enviarse
            <template v-if="correoContactoPrivacidad">
              al correo <a :href="`mailto:${correoContactoPrivacidad}`" class="font-bold text-emerald-300 underline">{{ correoContactoPrivacidad }}</a>
            </template>
            <template v-else>
              por los canales de soporte publicados en la plataforma
            </template>.
          </p>
          <ul class="mt-3 space-y-2 text-sm leading-7 text-white/75">
            <li><strong>Consultas:</strong> se responderán en un término máximo de <strong>10 días hábiles</strong> contados desde su recepción (prorrogables hasta por 5 días hábiles adicionales informando los motivos).</li>
            <li><strong>Reclamos (corrección, actualización o supresión):</strong> se atenderán en un término máximo de <strong>15 días hábiles</strong> desde el día siguiente a su recibo (prorrogables hasta por 8 días hábiles adicionales).</li>
          </ul>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">6. Transferencia y Transmisión a Terceros Encargados</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Para operar el servicio compartimos únicamente los datos estrictamente necesarios con terceros encargados o aliados: <strong>Wompi</strong> (procesamiento de pagos), <strong>Cloudinary</strong> (almacenamiento de fotografías e imágenes de catálogo/perfil) y las agencias operadoras o proveedores titulares de los servicios o productos que hayas contratado. No comercializamos tus datos personales con terceros.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">7. Seguridad de la Información y Almacenamiento Local</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Implementamos cifrado en tránsito mediante TLS/HTTPS, autenticación mediante tokens JWT con rotación y revocación, control de accesos por rol y validaciones en servidor. Adicionalmente, el navegador puede almacenar temporalmente tokens de sesión, carrito por usuario y mapas sin conexión en IndexedDB para el uso en campo durante el recorrido; dicha caché local se depura al cerrar sesión o limpiar los datos del navegador.
          </p>
        </section>
      </div>
    </main>
  </div>
</template>
