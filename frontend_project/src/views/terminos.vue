<script setup>
import { computed, onMounted } from 'vue'
import { useConfigLegal } from '@/composables/useConfigLegal'

const { configLegal, cargarConfigLegal } = useConfigLegal()

onMounted(() => {
  cargarConfigLegal()
})

const tramosCancelacion = computed(() => configLegal.politica_cancelacion?.tours || [])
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
          <p class="mb-3 text-xs font-bold uppercase tracking-[0.18em] text-emerald-100/75">Marco Legal · República de Colombia</p>
          <h1 class="text-3xl font-black tracking-tight sm:text-5xl">Términos y Condiciones de Uso</h1>
          <p class="mt-4 text-base leading-7 text-emerald-50/85">
            Condiciones generales aplicables al uso de la plataforma {{ configLegal.razon_social }}, la reserva de paquetes turísticos y la compra de productos locales.
          </p>
          <div class="mt-5 flex flex-wrap gap-2 text-xs font-semibold text-emerald-100">
            <span class="rounded-full bg-black/25 px-3.5 py-1.5">{{ configLegal.ciudad }}</span>
            <span v-if="configLegal.nit" class="rounded-full bg-black/25 px-3.5 py-1.5">NIT {{ configLegal.nit }}</span>
            <span v-if="configLegal.rnt" class="rounded-full bg-black/25 px-3.5 py-1.5">RNT {{ configLegal.rnt }}</span>
          </div>
        </div>
      </header>

      <div class="mt-8 space-y-6 pb-12">
        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">1. Objeto y Naturaleza de Intermediación</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            {{ configLegal.razon_social }} opera como plataforma tecnológica de intermediación que conecta a viajeros con agencias operadoras de turismo y proveedores locales en la región amazónica colombiana. Cada agencia operadora (con su respectivo Registro Nacional de Turismo — RNT y cumplimiento de Normas Técnicas Sectoriales de turismo de aventura verificables ante ONAC cuando aplique) y cada proveedor son responsables directos de la prestación efectiva, seguridad, calidad e idoneidad de los servicios o bienes ofrecidos.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">2. Registro, Verificación y Cuentas de Usuario</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Para reservar tours o adquirir productos debes ser mayor de edad o contar con capacidad legal vigente, suministrar datos veraces y completar la verificación de tu correo electrónico. El usuario es responsable de la custodia de sus credenciales de acceso. El registro documental de NIT, RUT o RNT por parte de agencias y proveedores es validado en formato y queda sujeto a revisión administrativa manual.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">3. Precios, Aporte Ecológico (1%) y Pagos vía Wompi</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Todos los precios se expresan en pesos colombianos (COP) y son calculados y validados en el servidor al momento de registrar la orden. Las reservas de paquetes incluyen un aporte ecológico equivalente al 1% del subtotal de expediciones. Al confirmar el pedido, los cupos e inventario quedan reservados temporalmente durante 30 minutos en estado <strong>Pendiente</strong>; si no se completa el pago dentro de ese plazo, la orden expira y libera automáticamente los cupos y el stock.
          </p>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Los pagos electrónicos se procesan externamente a través de la pasarela <strong>Wompi</strong>. {{ configLegal.razon_social }} no solicita ni almacena números completos de tarjetas de crédito/débito ni códigos CVV en sus servidores.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">4. Política Unificada de Cancelación, Cupos y Devoluciones</h2>
          <div class="mt-4 space-y-5 text-sm leading-7 text-white/75">
            <div>
              <h3 class="font-bold text-white">4.1. Pedidos en estado Pendiente</h3>
              <p class="mt-1">
                Mientras una orden permanezca en estado de pago <strong>Pendiente</strong> (sin confirmación de cobro), puedes cancelarla en cualquier momento o esperar su vencimiento automático a los 30 minutos, liberando cupos e inventario sin cargo alguno.
              </p>
            </div>

            <div>
              <h3 class="font-bold text-white">4.2. Paquetes turísticos confirmados (Pagados)</h3>
              <p class="mt-1">
                El viajero puede cancelar hasta el mismo día de la actividad (según la fecha calendario oficial en zona horaria <strong>America/Bogota</strong>). En todos los casos (<code class="text-emerald-300">días ≥ 0</code>), los cupos reservados se liberan inmediatamente para otros viajeros. La escala de reembolso estimada por anticipación es:
              </p>
              <ul class="mt-3 space-y-2 rounded-2xl border border-white/10 bg-black/25 p-4">
                <li v-for="tramo in tramosCancelacion" :key="tramo.etiqueta" class="flex items-center gap-2.5 text-sm text-white/85">
                  <span class="h-2 w-2 rounded-full bg-emerald-400"></span>
                  <span>{{ tramo.etiqueta }}</span>
                </li>
              </ul>
              <p class="mt-3 text-xs text-amber-200/90">
                Nota de conciliación: Las devoluciones monetarias de pedidos pagados no se ejecutan de forma automática sobre tu medio de pago (salvo anulación directa procesada por Wompi) y requieren conciliación con soporte y el operador turístico. Si la agencia operadora anula una salida o reserva confirmada, aplica reembolso del 100% al viajero.
              </p>
            </div>

            <div>
              <h3 class="font-bold text-white">4.3. Productos físicos confirmados y derecho de retracto</h3>
              <p class="mt-1">
                Solo se permite la cancelación directa sin costo mientras el pedido se encuentre en estado <strong>Pendiente de Empaque</strong>, caso en el cual el stock se repone automáticamente y la devolución monetaria del 100% queda sujeta a conciliación. Una vez despachado (estados <strong>Enviado</strong>, <strong>En Tránsito</strong> o <strong>Llegó</strong>), deberás esperar la entrega para solicitar una devolución tras recibir el producto.
              </p>
              <p class="mt-2">
                En concordancia con la <strong>Ley 1480 de 2011 (Estatuto del Consumidor)</strong>, para compras de productos físicos aplica el derecho de retracto dentro de los 5 días hábiles siguientes a la entrega del bien, sujeto a las condiciones legales de integridad del producto y verificación correspondiente.
              </p>
            </div>
          </div>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">5. Envíos y Entregas de Productos Físicos</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            Cuando tu pedido incluya productos físicos, deberás suministrar datos completos y verificables de contacto y dirección de entrega en Colombia. Podrás consultar el avance real del despacho desde tu panel según los estados registrados por el proveedor (Pendiente de Empaque, Enviado, En Tránsito, Llegó y Entregado).
          </p>
        </section>

        <section class="rounded-3xl border border-amber-300/20 bg-amber-300/[0.06] p-6 sm:p-8">
          <h2 class="text-xl font-black text-amber-200">6. Turismo Sostenible y Prevención contra la ESCNNA</h2>
          <p class="mt-3 text-sm leading-7 text-amber-50/85">
            En estricto cumplimiento de la <strong>Ley 679 de 2001</strong>, la <strong>Ley 1336 de 2009</strong> y demás normas concordantes de la República de Colombia, {{ configLegal.razon_social }} rechaza de forma absoluta la explotación sexual comercial de niños, niñas y adolescentes (ESCNNA) y cualquier forma de turismo ilícito, tráfico de fauna/flora o daño ambiental. Los prestadores y viajeros están obligados a respetar la normativa ambiental y las comunidades locales.
          </p>
        </section>

        <section class="rounded-3xl border border-white/10 bg-white/[0.04] p-6 sm:p-8">
          <h2 class="text-xl font-black text-emerald-300">7. Propiedad Intelectual, PQR y Ley Aplicable</h2>
          <p class="mt-3 text-sm leading-7 text-white/75">
            El diseño, software, marcas y contenidos propios de {{ configLegal.razon_social }} están protegidos por la legislación colombiana de propiedad intelectual. Para peticiones, quejas, reclamos o solicitudes de conciliación, puedes contactarnos
            <template v-if="configLegal.correo_soporte">
              a través del correo <a :href="`mailto:${configLegal.correo_soporte}`" class="font-bold text-emerald-300 underline">{{ configLegal.correo_soporte }}</a>
            </template>
            <template v-else>
              por los canales oficiales de atención publicados en la plataforma
            </template>.
            Estos términos se rigen por las leyes de la República de Colombia.
          </p>
        </section>
      </div>
    </main>
  </div>
</template>
