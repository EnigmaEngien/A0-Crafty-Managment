export default async function registerCraftySurface(surfaces) {
  surfaces.registerSurface({
    id: "crafty-manager",
    title: "Crafty",
    icon: "dns",
    order: 36,
    modalPath: "/plugins/crafty_manager/webui/main.html",
  });
}
