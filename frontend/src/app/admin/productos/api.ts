export type AdminAccess = { username: string; can_manage: boolean; can_register: boolean; is_group_admin: boolean; branch_id: string | null; branch_name: string | null };

export class CatalogError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

export type GroupDirectory = {
  businesses: { id: string; name: string }[];
  branches: { id: string; name: string; business_id: string }[];
};

export type Option = { id: string; name: string };

export type Variant = {
  id: string;
  name: string;
  price: string;
  preparation_area_id: string | null;
  is_available: boolean;
};

export type Product = {
  id: string;
  category_id: string;
  code: string;
  name: string;
  description: string | null;
  is_active: boolean;
  variants: Variant[];
};

export async function catalogRequest<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response;
  try {
    const headers = new Headers(options?.headers);
    headers.set("X-Kiki-Admin", "1");
    response = await fetch(`/api/kiki/${path}`, { cache: "no-store", ...options, headers });
  } catch {
    throw new Error("No se pudo conectar al catálogo. Intenta de nuevo.");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const messages: Record<string, string> = {
      "Authentication required": "Tu sesión terminó. Vuelve a iniciar sesión.",
      "Invalid credentials": "El usuario o la contraseña son incorrectos.",
      "Catalog access denied": "Esta cuenta no tiene permiso para esta operación en la sucursal.",
      "Too many login attempts": "Hay demasiados intentos de inicio de sesión. Intenta en un minuto.",
      "Username already exists": "Ese nombre de usuario ya está registrado.",
      "Role unavailable in Santa Rosa": "El rol no está disponible en Santa Rosa.",
      "User registration denied": "Tu cuenta no tiene permiso para registrar usuarios.",
      "Invalid authentication request": "Revisa los datos y la longitud de la contraseña.",
      "Business unavailable": "El negocio seleccionado ya no está disponible.",
      "Branch code already exists": "Ese código de sucursal ya está en uso en el negocio.",
      "Branch unavailable": "La sucursal seleccionada ya no está disponible.",
      "Role unavailable in branch": "El rol seleccionado ya no está disponible.",
      "Group administration denied": "Esta cuenta no tiene acceso de grupo.",
      "Shared catalog requires group administration": "Solo la cuenta maestra puede cambiar el catálogo compartido.",
      "Invalid branch": "Selecciona una sucursal válida.",
      "Category not found": "La categoría ya no está disponible.",
      "Preparation area not found": "El área de preparación ya no está disponible.",
      "Product not found": "No se encontró el producto.",
      "Variant not found": "No se encontró la presentación en esta sucursal.",
      "Variant code already exists for this product": "Dos presentaciones tienen el mismo código. Usa nombres distintos.",
      "Branch not found": "No se encontró la sucursal Santa Rosa.",
      "Product code already exists for this business": "Ya existe un producto con ese código.",
    };
    const message = typeof body?.detail === "string" ? messages[body.detail] : undefined;
    if (response.status === 401 && !path.startsWith("auth/")) {
      window.dispatchEvent(new Event("kiki-session-ended"));
    }
    throw new CatalogError(message ?? (response.status === 422
      ? "Revisa los datos del producto y el formato del precio."
      : "No se pudo completar la operación. Comprueba que la API esté disponible."), response.status);
  }
  return response.status === 204 ? undefined as T : response.json();
}

export function messageOf(error: unknown) {
  return error instanceof Error ? error.message : "Ocurrió un error al consultar el catálogo.";
}

export const dollars = new Intl.NumberFormat("es-EC", { style: "currency", currency: "USD" });
