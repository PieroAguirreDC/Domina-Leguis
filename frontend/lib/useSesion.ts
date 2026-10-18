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
        const p = await api<Perfil>("/perfil/yo");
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