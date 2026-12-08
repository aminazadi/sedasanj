import Flutter
import UIKit
import UniformTypeIdentifiers

@main
@objc class AppDelegate: FlutterAppDelegate, UIDocumentPickerDelegate {
  private var backupFolderResult: FlutterResult?

  override func application(
    _ application: UIApplication,
    didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
  ) -> Bool {
    GeneratedPluginRegistrant.register(with: self)
    if let registrar = self.registrar(forPlugin: "JalaseMultichannelCapture") {
      MultichannelCapture.register(with: registrar.messenger())
    }
    if let registrar = self.registrar(forPlugin: "JalaseLocalStorage") {
      let channel = FlutterMethodChannel(
        name: "jalase_negar/local_storage", binaryMessenger: registrar.messenger()
      )
      channel.setMethodCallHandler { [weak self] call, result in
        self?.handleLocalStorage(call, result: result)
      }
    }
    return super.application(application, didFinishLaunchingWithOptions: launchOptions)
  }

  private func handleLocalStorage(_ call: FlutterMethodCall, result: @escaping FlutterResult) {
    switch call.method {
    case "pickBackupFolder":
      guard backupFolderResult == nil, var presenter = window?.rootViewController else {
        result(backupDestinationError())
        return
      }
      while let presented = presenter.presentedViewController { presenter = presented }
      let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.folder])
      backupFolderResult = result
      picker.delegate = self
      presenter.present(picker, animated: true)
    case "writeBackup":
      guard let arguments = call.arguments as? [String: String],
            let folder = arguments["folder"], let bookmark = Data(base64Encoded: folder),
            let source = arguments["source"], let name = arguments["name"] else {
        result(backupDestinationError())
        return
      }
      DispatchQueue.global(qos: .utility).async {
        do {
          try self.writeBackup(bookmark, source: source, name: name)
          DispatchQueue.main.async { result(nil) }
        } catch {
          DispatchQueue.main.async { result(self.backupDestinationError()) }
        }
      }
    default:
      result(FlutterMethodNotImplemented)
    }
  }

  func documentPicker(_ controller: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
    defer { backupFolderResult = nil }
    guard let url = urls.first, url.startAccessingSecurityScopedResource() else {
      backupFolderResult?(backupDestinationError())
      return
    }
    defer { url.stopAccessingSecurityScopedResource() }
    do {
      let bookmark = try url.bookmarkData()
      backupFolderResult?([
        "locator": bookmark.base64EncodedString(), "label": url.lastPathComponent,
      ])
    } catch {
      backupFolderResult?(backupDestinationError())
    }
  }

  func documentPickerWasCancelled(_ controller: UIDocumentPickerViewController) {
    backupFolderResult?(nil)
    backupFolderResult = nil
  }

  private func writeBackup(_ bookmark: Data, source: String, name: String) throws {
    var stale = false
    let folder = try URL(
      resolvingBookmarkData: bookmark, bookmarkDataIsStale: &stale
    )
    guard !stale, folder.startAccessingSecurityScopedResource() else {
      throw CocoaError(.fileWriteNoPermission)
    }
    defer { folder.stopAccessingSecurityScopedResource() }

    let manager = FileManager.default
    var coordinationError: NSError?
    var writeError: Error?
    NSFileCoordinator().coordinate(
      writingItemAt: folder, options: [], error: &coordinationError
    ) { coordinatedFolder in
      let destination = coordinatedFolder.appendingPathComponent(name)
      let temporary = coordinatedFolder.appendingPathComponent(name + ".partial")
      do {
        try manager.copyItem(at: URL(fileURLWithPath: source), to: temporary)
        try manager.moveItem(at: temporary, to: destination)
      } catch {
        try? manager.removeItem(at: temporary)
        writeError = error
      }
    }
    if let error = coordinationError { throw error }
    if let error = writeError { throw error }
  }

  private func backupDestinationError() -> FlutterError {
    FlutterError(code: "backup_destination", message: "Could not access backup folder", details: nil)
  }
}
