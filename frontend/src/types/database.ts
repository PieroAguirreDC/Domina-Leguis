Need to install the following packages:
supabase@2.119.0
Ok to proceed? (y) 
export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "14.5"
  }
  graphql_public: {
    Tables: {
      [_ in never]: never
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      graphql: {
        Args: {
          extensions?: Json
          operationName?: string
          query?: string
          variables?: Json
        }
        Returns: Json
      }
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
  public: {
    Tables: {
      borradores: {
        Row: {
          cliente_id: string
          consulta_id: string
          creado_en: string
          id: string
          pagado_en: string | null
          precio: number
          rama: Database["public"]["Enums"]["rama_legal"]
          ruta_archivo: string | null
          titulo: string
          vista_previa: string
        }
        Insert: {
          cliente_id: string
          consulta_id: string
          creado_en?: string
          id?: string
          pagado_en?: string | null
          precio: number
          rama: Database["public"]["Enums"]["rama_legal"]
          ruta_archivo?: string | null
          titulo: string
          vista_previa: string
        }
        Update: {
          cliente_id?: string
          consulta_id?: string
          creado_en?: string
          id?: string
          pagado_en?: string | null
          precio?: number
          rama?: Database["public"]["Enums"]["rama_legal"]
          ruta_archivo?: string | null
          titulo?: string
          vista_previa?: string
        }
        Relationships: [
          {
            foreignKeyName: "borradores_cliente_id_fkey"
            columns: ["cliente_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "borradores_consulta_id_fkey"
            columns: ["consulta_id"]
            isOneToOne: false
            referencedRelation: "consultas"
            referencedColumns: ["id"]
          },
        ]
      }
      citas: {
        Row: {
          abogado_id: string
          actualizado_en: string
          cliente_id: string
          consulta_id: string
          creado_en: string
          estado: Database["public"]["Enums"]["estado_cita"]
          horario_id: string
          id: string
          modalidad: Database["public"]["Enums"]["modalidad_cita"]
          notificado_abogado_en: string | null
          precio: number
        }
        Insert: {
          abogado_id: string
          actualizado_en?: string
          cliente_id: string
          consulta_id: string
          creado_en?: string
          estado?: Database["public"]["Enums"]["estado_cita"]
          horario_id: string
          id?: string
          modalidad?: Database["public"]["Enums"]["modalidad_cita"]
          notificado_abogado_en?: string | null
          precio: number
        }
        Update: {
          abogado_id?: string
          actualizado_en?: string
          cliente_id?: string
          consulta_id?: string
          creado_en?: string
          estado?: Database["public"]["Enums"]["estado_cita"]
          horario_id?: string
          id?: string
          modalidad?: Database["public"]["Enums"]["modalidad_cita"]
          notificado_abogado_en?: string | null
          precio?: number
        }
        Relationships: [
          {
            foreignKeyName: "citas_abogado_id_fkey"
            columns: ["abogado_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "citas_cliente_id_fkey"
            columns: ["cliente_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "citas_consulta_id_fkey"
            columns: ["consulta_id"]
            isOneToOne: false
            referencedRelation: "consultas"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "citas_horario_id_fkey"
            columns: ["horario_id"]
            isOneToOne: false
            referencedRelation: "horarios"
            referencedColumns: ["id"]
          },
        ]
      }
      consultas: {
        Row: {
          abogado_id: string | null
          actualizado_en: string
          agente_activo: Database["public"]["Enums"]["agente"]
          cliente_id: string
          creado_en: string
          estado_caso: Database["public"]["Enums"]["estado_caso"] | null
          id: string
          rama: Database["public"]["Enums"]["rama_legal"] | null
          resumen: string | null
          titulo: string
        }
        Insert: {
          abogado_id?: string | null
          actualizado_en?: string
          agente_activo?: Database["public"]["Enums"]["agente"]
          cliente_id: string
          creado_en?: string
          estado_caso?: Database["public"]["Enums"]["estado_caso"] | null
          id?: string
          rama?: Database["public"]["Enums"]["rama_legal"] | null
          resumen?: string | null
          titulo?: string
        }
        Update: {
          abogado_id?: string | null
          actualizado_en?: string
          agente_activo?: Database["public"]["Enums"]["agente"]
          cliente_id?: string
          creado_en?: string
          estado_caso?: Database["public"]["Enums"]["estado_caso"] | null
          id?: string
          rama?: Database["public"]["Enums"]["rama_legal"] | null
          resumen?: string | null
          titulo?: string
        }
        Relationships: [
          {
            foreignKeyName: "consultas_abogado_id_fkey"
            columns: ["abogado_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "consultas_cliente_id_fkey"
            columns: ["cliente_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
        ]
      }
      documentos_legales: {
        Row: {
          contenido: string
          embedding: string
          fuente: string
          id: number
          metadata: Json
          rama: Database["public"]["Enums"]["rama_legal"]
          titulo: string | null
        }
        Insert: {
          contenido: string
          embedding: string
          fuente: string
          id?: never
          metadata?: Json
          rama: Database["public"]["Enums"]["rama_legal"]
          titulo?: string | null
        }
        Update: {
          contenido?: string
          embedding?: string
          fuente?: string
          id?: never
          metadata?: Json
          rama?: Database["public"]["Enums"]["rama_legal"]
          titulo?: string | null
        }
        Relationships: []
      }
      historial_estados: {
        Row: {
          cambiado_por: string | null
          consulta_id: string
          creado_en: string
          estado: Database["public"]["Enums"]["estado_caso"]
          id: number
        }
        Insert: {
          cambiado_por?: string | null
          consulta_id: string
          creado_en?: string
          estado: Database["public"]["Enums"]["estado_caso"]
          id?: never
        }
        Update: {
          cambiado_por?: string | null
          consulta_id?: string
          creado_en?: string
          estado?: Database["public"]["Enums"]["estado_caso"]
          id?: never
        }
        Relationships: [
          {
            foreignKeyName: "historial_estados_cambiado_por_fkey"
            columns: ["cambiado_por"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "historial_estados_consulta_id_fkey"
            columns: ["consulta_id"]
            isOneToOne: false
            referencedRelation: "consultas"
            referencedColumns: ["id"]
          },
        ]
      }
      horarios: {
        Row: {
          abogado_id: string
          estado: Database["public"]["Enums"]["estado_horario"]
          fin: string
          id: string
          inicio: string
          retenido_hasta: string | null
        }
        Insert: {
          abogado_id: string
          estado?: Database["public"]["Enums"]["estado_horario"]
          fin: string
          id?: string
          inicio: string
          retenido_hasta?: string | null
        }
        Update: {
          abogado_id?: string
          estado?: Database["public"]["Enums"]["estado_horario"]
          fin?: string
          id?: string
          inicio?: string
          retenido_hasta?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "horarios_abogado_id_fkey"
            columns: ["abogado_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
        ]
      }
      mensajes: {
        Row: {
          agente: Database["public"]["Enums"]["agente"] | null
          consulta_id: string
          contenido: string
          creado_en: string
          id: number
          metadata: Json
          remitente: Database["public"]["Enums"]["remitente"]
        }
        Insert: {
          agente?: Database["public"]["Enums"]["agente"] | null
          consulta_id: string
          contenido: string
          creado_en?: string
          id?: never
          metadata?: Json
          remitente: Database["public"]["Enums"]["remitente"]
        }
        Update: {
          agente?: Database["public"]["Enums"]["agente"] | null
          consulta_id?: string
          contenido?: string
          creado_en?: string
          id?: never
          metadata?: Json
          remitente?: Database["public"]["Enums"]["remitente"]
        }
        Relationships: [
          {
            foreignKeyName: "mensajes_consulta_id_fkey"
            columns: ["consulta_id"]
            isOneToOne: false
            referencedRelation: "consultas"
            referencedColumns: ["id"]
          },
        ]
      }
      pagos: {
        Row: {
          borrador_id: string | null
          cita_id: string | null
          cliente_id: string
          confirmado_en: string | null
          creado_en: string
          estado: Database["public"]["Enums"]["estado_pago"]
          id: string
          moneda: string
          monto: number
          proveedor: string
          proveedor_cargo_id: string | null
          proveedor_evento_id: string | null
        }
        Insert: {
          borrador_id?: string | null
          cita_id?: string | null
          cliente_id: string
          confirmado_en?: string | null
          creado_en?: string
          estado?: Database["public"]["Enums"]["estado_pago"]
          id?: string
          moneda?: string
          monto: number
          proveedor: string
          proveedor_cargo_id?: string | null
          proveedor_evento_id?: string | null
        }
        Update: {
          borrador_id?: string | null
          cita_id?: string | null
          cliente_id?: string
          confirmado_en?: string | null
          creado_en?: string
          estado?: Database["public"]["Enums"]["estado_pago"]
          id?: string
          moneda?: string
          monto?: number
          proveedor?: string
          proveedor_cargo_id?: string | null
          proveedor_evento_id?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "pagos_borrador_id_fkey"
            columns: ["borrador_id"]
            isOneToOne: false
            referencedRelation: "borradores"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "pagos_cita_id_fkey"
            columns: ["cita_id"]
            isOneToOne: false
            referencedRelation: "citas"
            referencedColumns: ["id"]
          },
          {
            foreignKeyName: "pagos_cliente_id_fkey"
            columns: ["cliente_id"]
            isOneToOne: false
            referencedRelation: "perfiles"
            referencedColumns: ["id"]
          },
        ]
      }
      perfiles: {
        Row: {
          activo: boolean
          apellido_materno: string | null
          apellido_paterno: string | null
          colegiatura: string | null
          correo: string
          creado_en: string
          dni: string | null
          dni_validado_en: string | null
          id: string
          nombres: string | null
          rama: Database["public"]["Enums"]["rama_legal"] | null
          rol: Database["public"]["Enums"]["rol_usuario"]
        }
        Insert: {
          activo?: boolean
          apellido_materno?: string | null
          apellido_paterno?: string | null
          colegiatura?: string | null
          correo: string
          creado_en?: string
          dni?: string | null
          dni_validado_en?: string | null
          id: string
          nombres?: string | null
          rama?: Database["public"]["Enums"]["rama_legal"] | null
          rol?: Database["public"]["Enums"]["rol_usuario"]
        }
        Update: {
          activo?: boolean
          apellido_materno?: string | null
          apellido_paterno?: string | null
          colegiatura?: string | null
          correo?: string
          creado_en?: string
          dni?: string | null
          dni_validado_en?: string | null
          id?: string
          nombres?: string | null
          rama?: Database["public"]["Enums"]["rama_legal"] | null
          rol?: Database["public"]["Enums"]["rol_usuario"]
        }
        Relationships: []
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      buscar_documentos: {
        Args: {
          cantidad?: number
          consulta_embedding: string
          filtro_rama: Database["public"]["Enums"]["rama_legal"]
        }
        Returns: {
          contenido: string
          fuente: string
          id: number
          similitud: number
          titulo: string
        }[]
      }
      mi_rol: {
        Args: never
        Returns: Database["public"]["Enums"]["rol_usuario"]
      }
    }
    Enums: {
      agente:
        | "secretaria"
        | "civil"
        | "laboral"
        | "contencioso"
        | "conciliatorio"
      estado_caso: "atendido" | "en_proceso" | "culminado"
      estado_cita: "pendiente_pago" | "por_reservar" | "reservada" | "cancelada"
      estado_horario: "libre" | "retenido" | "ocupado"
      estado_pago: "pendiente" | "pagado" | "fallido" | "reembolsado"
      modalidad_cita: "videollamada" | "presencial"
      rama_legal: "civil" | "laboral" | "contencioso" | "conciliatorio"
      remitente: "usuario" | "agente" | "sistema"
      rol_usuario: "cliente" | "abogado" | "admin"
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  graphql_public: {
    Enums: {},
  },
  public: {
    Enums: {
      agente: [
        "secretaria",
        "civil",
        "laboral",
        "contencioso",
        "conciliatorio",
      ],
      estado_caso: ["atendido", "en_proceso", "culminado"],
      estado_cita: ["pendiente_pago", "por_reservar", "reservada", "cancelada"],
      estado_horario: ["libre", "retenido", "ocupado"],
      estado_pago: ["pendiente", "pagado", "fallido", "reembolsado"],
      modalidad_cita: ["videollamada", "presencial"],
      rama_legal: ["civil", "laboral", "contencioso", "conciliatorio"],
      remitente: ["usuario", "agente", "sistema"],
      rol_usuario: ["cliente", "abogado", "admin"],
    },
  },
} as const
