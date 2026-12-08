"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "./supabase";
import { api, inicioPorRol, type Perfil } from "./api";

// Protege una página: si no hay sesión, vuelve al ingreso;
// si el rol no corresponde, lo manda a su propia página.
export function useSesion(rolesPermitidos: Perfil["rol"][]) {
  const router = useRouter();
  const [perfil, setPerfil] = useState<Perfil | null>(null);
  const roles = rolesPermitidos.join(",");

  useEffect(() => {
    let activo = true;
    (async () => {
      const { data } = await supabase.auth.getSession();
      if (!data.session) {
        router.replace("/");
        return;
      }
      try {
        let p = await api<Perfil>("/perfil/yo");
        // Primera vez que un cliente ingresa: guarda en su perfil el DNI que validó al registrarse
        const dni = data.session.user.user_metadata?.dni;
        if (p.rol === "cliente" && !p.dni_validado_en && dni) {
          try {
            await api("/registro/validar-dni", { method: "POST", body: JSON.stringify({ dni }) });
            p = await api<Perfil>("/perfil/yo");
          } catch {
            // Si falla, se reintenta la próxima vez que ingrese
          }
        }
        // Si aceptó el aviso al registrarse, se guarda en su perfil
        const version = data.session.user.user_metadata?.consentimiento;
        if (p.rol === "cliente" && !p.consentimiento_en && version) {
          try {
            await api("/perfil/consentimiento", { method: "POST", body: JSON.stringify({ version }) });
            p = await api<Perfil>("/perfil/yo");
          } catch {
            // Si falla, el chat se lo vuelve a pedir
          }
        }
        if (!roles.split(",").includes(p.rol)) {
          router.replace(inicioPorRol(p.rol));
          return;
        }
        if (activo) setPerfil(p);
      } catch {
        await supabase.auth.signOut();
        router.replace("/");
      }
    })();
    return () => {
      activo = false;
    };
  }, [router, roles]);

  async function salir() {
    await supabase.auth.signOut();
    router.replace("/");
  }

  return { perfil, salir };
}