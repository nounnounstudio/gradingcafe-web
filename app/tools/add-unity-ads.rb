# Hängt UnityAds.xcframework (von Codemagic nach app/ios/App geladen) in das App-Ziel. Läuft bei jedem iOS-Build.
require 'xcodeproj'
ios = File.expand_path('../ios/App', __dir__)
abort('FEHLER: UnityAds.xcframework fehlt in ios/App') unless File.directory?("#{ios}/UnityAds.xcframework")
proj = Xcodeproj::Project.open("#{ios}/App.xcodeproj")
app = proj.targets.find { |t| t.name == 'App' } or abort('App-Ziel fehlt')
if proj.files.any? { |f| f.path.to_s.end_with?('UnityAds.xcframework') }
  puts 'Unity Ads: Framework ist schon eingebunden'
else
  ref = proj.frameworks_group.new_file('UnityAds.xcframework')
  app.frameworks_build_phase.add_file_reference(ref, true)
  app.build_configurations.each do |c|
    flags = Array(c.build_settings['OTHER_LDFLAGS'] || ['$(inherited)'])
    flags << '-ObjC' unless flags.include?('-ObjC')
    c.build_settings['OTHER_LDFLAGS'] = flags
  end
  proj.save
  puts 'Unity Ads: Framework eingebunden'
end
