//! Native credential storage and the consent-bound optional Intelligence gateway.

pub mod credentials;
pub mod intelligence;

/// Store applications receive executable updates from their platform distributor.
#[cfg(mobile)]
#[tauri::mobile_entry_point]
pub fn run() {
    tauri::Builder::default()
        .manage(intelligence::Gateway::default())
        .invoke_handler(tauri::generate_handler![intelligence::dars_intelligence])
        .run(tauri::generate_context!())
        .expect("DARS mobile failed to start");
}
pub mod updater;
