declare module "glob:*" {
    const modules: Record<string, Record<string, unknown> & { default: unknown }>;
    export default modules;
}
