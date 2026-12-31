# Legt app/firebase/GoogleService-Info.plist in das App-Ziel (Firebase Analytics). Läuft bei jedem iOS-Build.
require 'xcodeproj'
require 'fileutils'
ios = File.expand_path('../ios/App', __dir__)
quelle = File.expand_path('../firebase/GoogleService-Info.plist', __dir__)
abort('FEHLER: app/firebase/GoogleService-Info.plist fehlt') unless File.file?(quelle)
FileUtils.cp(quelle, "#{ios}/App/GoogleService-Info.plist")
proj = Xcodeproj::Project.open("#{ios}/App.xcodeproj")
app = proj.targets.find { |t| t.name == 'App' } or abort('App-Ziel fehlt')
unless proj.files.any? { |f| f.path.to_s.end_with?('GoogleService-Info.plist') }
  app.add_resources([(proj.main_group['App'] || proj.main_group).new_reference('GoogleService-Info.plist')])
  proj.save
end
puts 'Firebase: GoogleService-Info.plist eingebunden'
