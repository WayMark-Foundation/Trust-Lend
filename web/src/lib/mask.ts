export function maskIdNumber(id: string): string {
  if (id.length <= 4) return id;

  return "X".repeat(id.length - 4) + id.slice(-4);
}
