import React, { useState } from "react";
import axios from "axios";

function App() {
  const [car, setCar] = useState("");
  const [specs, setSpecs] = useState(null);
  const [narration, setNarration] = useState("");
  const [audioUrl, setAudioUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [wallpaperPrompt, setWallpaperPrompt] = useState("");
  const [car1, setCar1] = useState("");
  const [car2, setCar2] = useState("");
  const [chatMessage, setChatMessage] = useState("");
  const [chatHistory, setChatHistory] = useState([]);
  const [showTrimSelector, setShowTrimSelector] = useState(false);
  const [availableTrims, setAvailableTrims] = useState([]);
  const [selectedCar, setSelectedCar] = useState("");
  const [darkMode, setDarkMode] = useState(false);

  const handleExplore = async () => {
    if (!car) return;
    setLoading(true);
    setError("");
    setSpecs(null);
    setNarration("");
    setAudioUrl("");
    setShowTrimSelector(false);
    setAvailableTrims([]);

    try {
      const specRes = await axios.get(
        `http://127.0.0.1:8000/get_specs?car=${encodeURIComponent(car)}`
      );

      if (specRes.data.error) {
        setError(specRes.data.error);
        setLoading(false);
        return;
      }

      if (specRes.data.multiple_trims && specRes.data.trims) {
        setAvailableTrims(specRes.data.trims);
        setShowTrimSelector(true);
        setSelectedCar(car);
        setLoading(false);
        return;
      }

      await processCarData(specRes.data, car);
    } catch (err) {
      console.error(err);
      setError("Failed to fetch data. Make sure the backend is running.");
    } finally {
      setLoading(false);
    }
  };

  const processCarData = async (carSpecs, carName) => {
    setSpecs(carSpecs);

    try {
      const narrRes = await axios.post("http://127.0.0.1:8000/generate_narration", {
        car: carName,
        specs: carSpecs
      });

      setNarration(narrRes.data.narration);

      const audioRes = await axios.post(
        "http://127.0.0.1:8000/text_to_speech",
        { text: narrRes.data.narration },
        { responseType: "blob" }
      );

      const url = URL.createObjectURL(audioRes.data);
      setAudioUrl(url);
    } catch (err) {
      console.error(err);
      setError("Failed to generate narration or audio.");
    }
  };

  const handleTrimSelection = async (selectedTrim) => {
    setShowTrimSelector(false);
    setLoading(true);
    
    try {
      const trimRes = await axios.post("http://127.0.0.1:8000/process_trim_selection", {
        car_name: selectedCar,
        selected_trim: selectedTrim
      });

      if (trimRes.data.error) {
        setError(trimRes.data.error);
        setLoading(false);
        return;
      }

      await processCarData(trimRes.data, selectedCar);
    } catch (err) {
      console.error(err);
      setError("Failed to process selected trim.");
    } finally {
      setLoading(false);
    }
  };

  const handleChat = () => {
    if (!chatMessage.trim()) return;
    const newMessage = { type: 'user', text: chatMessage };
    setChatHistory([...chatHistory, newMessage]);
    setChatMessage("");
    setTimeout(() => {
      const aiResponse = { type: 'ai', text: `As a ${car || 'car'}, I think ${chatMessage} is absolutely fascinating! Let me tell you what I really think...` };
      setChatHistory(prev => [...prev, aiResponse]);
    }, 1000);
  };

  return (
    <div className={`min-h-screen transition-colors duration-300 ${
      darkMode 
        ? 'bg-gradient-to-br from-gray-900 via-slate-900 to-gray-900 text-gray-100' 
        : 'bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50 text-gray-900'
    }`}>
      {/* Header */}
      <header className={`${darkMode ? 'bg-gray-800/80 border-gray-700' : 'bg-white/80 border-gray-200'} backdrop-blur-sm shadow-sm border-b transition-colors duration-300`}>
        <div className="container mx-auto px-6 py-6">
          <div className="flex justify-between items-center">
            <div className="flex-1"></div>
            <div className="flex-1 text-center">
              <h1 className="text-4xl font-bold bg-gradient-to-r from-blue-600 via-purple-600 to-indigo-600 bg-clip-text text-transparent">
                CarVerse AI
              </h1>
              <p className={`mt-2 font-medium ${darkMode ? 'text-gray-300' : 'text-gray-600'}`}>
                The Ultimate AI-Powered Car Experience
              </p>
            </div>
            <div className="flex-1 flex justify-end">
              {/* Dark Mode Toggle */}
              <button
                onClick={() => setDarkMode(!darkMode)}
                className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors duration-300 ${
                  darkMode ? 'bg-blue-600' : 'bg-gray-300'
                }`}
              >
                <span
                  className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform duration-300 ${
                    darkMode ? 'translate-x-6' : 'translate-x-1'
                  }`}
                />
                <span className="sr-only">Toggle dark mode</span>
              </button>
            </div>
          </div>
        </div>
      </header>

      <div className="container mx-auto px-6 py-12 space-y-8">
        
        {/* Hero Section */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-gray-900 border border-gray-700' 
            : 'bg-gradient-to-br from-white to-blue-50 border border-blue-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">Explore Any Car</h2>
          <div className="flex flex-col md:flex-row gap-4 justify-center items-center">
            <input
              value={car}
              onChange={(e) => setCar(e.target.value)}
              placeholder="Enter a car (e.g., Ferrari SF90)"
              className={`px-6 py-4 rounded-xl w-full md:w-96 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 ${
                darkMode 
                  ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                  : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
              }`}
            />
            <button
              onClick={handleExplore}
              disabled={loading}
              className="px-8 py-4 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 rounded-xl font-semibold text-lg text-white transition-all duration-200 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed shadow-lg"
            >
              {loading ? "Loading..." : "Explore"}
            </button>
          </div>
          {error && <p className="text-red-400 text-center mt-4 font-medium">{error}</p>}
        </section>

        {/* Specs + Narration */}
        {specs && (
          <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
            darkMode 
              ? 'bg-gray-800 border border-gray-700' 
              : 'bg-white border border-gray-100'
          }`}>
            <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-indigo-600 to-purple-600 bg-clip-text text-transparent">Car Analysis</h2>
            <div className="grid md:grid-cols-2 gap-8">
              {/* Car Specs Card */}
              <div className={`rounded-xl p-6 transition-colors duration-300 ${
                darkMode 
                  ? 'bg-gradient-to-br from-blue-900/50 to-indigo-900/50 border border-blue-700' 
                  : 'bg-gradient-to-br from-blue-50 to-indigo-50 border border-blue-200'
              }`}>
                <h3 className={`text-xl font-bold mb-4 ${darkMode ? 'text-blue-300' : 'text-blue-800'}`}>Specifications</h3>
                <div className="space-y-3">
                  {Object.entries(specs).map(([key, value]) => (
                    <div key={key} className={`flex justify-between items-center py-2 border-b last:border-b-0 ${
                      darkMode ? 'border-gray-600' : 'border-gray-200'
                    }`}>
                      <span className={`font-medium capitalize ${
                        darkMode ? 'text-gray-300' : 'text-gray-700'
                      }`}>
                        {key.replace(/_/g, " ")}:
                      </span>
                      <span className={`font-mono text-sm ${
                        darkMode ? 'text-gray-100' : 'text-gray-900'
                      }`}>
                        {value || "Unknown"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* AI Narration Card */}
              <div className={`rounded-xl p-6 transition-colors duration-300 ${
                darkMode 
                  ? 'bg-gradient-to-br from-purple-900/50 to-pink-900/50 border border-purple-700' 
                  : 'bg-gradient-to-br from-purple-50 to-pink-50 border border-purple-200'
              }`}>
                <h3 className={`text-xl font-bold mb-4 ${darkMode ? 'text-purple-300' : 'text-purple-800'}`}>AI Narration</h3>
                <div className={`rounded-lg p-4 mb-4 min-h-[120px] border transition-colors duration-300 ${
                  darkMode 
                    ? 'bg-gray-700 border-gray-600' 
                    : 'bg-white border-gray-200'
                }`}>
                  <p className={`leading-relaxed ${darkMode ? 'text-gray-200' : 'text-gray-700'}`}>{narration}</p>
                </div>
                {audioUrl && (
                  <div className="flex items-center gap-3">
                    <audio controls src={audioUrl} className="w-full" />
                  </div>
                )}
              </div>
            </div>
          </section>
        )}

        {/* Wallpaper Generator */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-green-900/20 border border-green-700' 
            : 'bg-gradient-to-br from-white to-green-50 border border-green-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-green-600 to-emerald-600 bg-clip-text text-transparent">Wallpaper Generator</h2>
          <div className="flex flex-col md:flex-row gap-4 justify-center items-center">
            <input
              value={wallpaperPrompt}
              onChange={(e) => setWallpaperPrompt(e.target.value)}
              placeholder="Ferrari SF90 in Cyberpunk Tokyo"
              className={`px-6 py-4 rounded-xl w-full md:w-96 focus:outline-none focus:ring-2 focus:ring-green-500 focus:border-green-500 transition-all duration-200 ${
                darkMode 
                  ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                  : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
              }`}
            />
            <button className="px-8 py-4 bg-gradient-to-r from-green-600 to-emerald-600 hover:from-green-700 hover:to-emerald-700 rounded-xl font-semibold text-lg text-white transition-all duration-200 transform hover:scale-105 shadow-lg">
              Generate Wallpaper
            </button>
          </div>
          <div className="mt-6 text-center text-gray-500">
            <p>AI-generated car wallpapers coming soon...</p>
          </div>
        </section>

        {/* Car Battle Mode */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-red-900/20 border border-red-700' 
            : 'bg-gradient-to-br from-white to-red-50 border border-red-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-red-600 to-orange-600 bg-clip-text text-transparent">Car Battle Mode</h2>
          <div className="flex flex-col md:flex-row gap-4 justify-center items-center mb-6">
            <input
              value={car1}
              onChange={(e) => setCar1(e.target.value)}
              placeholder="Select Car 1: Ferrari SF90"
              className={`px-6 py-4 rounded-xl w-full md:w-64 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500 transition-all duration-200 ${
                darkMode 
                  ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                  : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
              }`}
            />
            <div className="text-2xl font-bold text-red-600">VS</div>
            <input
              value={car2}
              onChange={(e) => setCar2(e.target.value)}
              placeholder="Select Car 2: Lamborghini Aventador"
              className={`px-6 py-4 rounded-xl w-full md:w-64 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 ${
                darkMode 
                  ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                  : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
              }`}
            />
          </div>
          <div className="text-center">
            <button className="px-8 py-4 bg-gradient-to-r from-red-600 to-orange-600 hover:from-red-700 hover:to-orange-700 rounded-xl font-semibold text-lg text-white transition-all duration-200 transform hover:scale-105 shadow-lg">
              Battle
            </button>
          </div>
          <div className="mt-6 text-center text-gray-500">
            <p>Epic car battles with AI commentary coming soon...</p>
          </div>
        </section>

        {/* AI Car Personality */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-indigo-900/20 border border-indigo-700' 
            : 'bg-gradient-to-br from-white to-indigo-50 border border-indigo-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-indigo-600 to-blue-600 bg-clip-text text-transparent">AI Car Personality</h2>
          <div className="max-w-2xl mx-auto">
            <div className={`rounded-xl p-4 mb-4 h-64 overflow-y-auto border transition-colors duration-300 ${
              darkMode 
                ? 'bg-gray-700 border-gray-600' 
                : 'bg-gray-50 border-gray-200'
            }`}>
              {chatHistory.length === 0 ? (
                <p className="text-gray-500 text-center mt-20">Ask this car anything...</p>
              ) : (
                <div className="space-y-4">
                  {chatHistory.map((msg, index) => (
                    <div key={index} className={`flex ${msg.type === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div className={`max-w-xs px-4 py-2 rounded-lg ${
                        msg.type === 'user' 
                          ? 'bg-blue-600 text-white' 
                          : darkMode 
                            ? 'bg-gray-600 text-gray-200' 
                            : 'bg-gray-200 text-gray-800'
                      }`}>
                        {msg.text}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="flex gap-2">
              <input
                value={chatMessage}
                onChange={(e) => setChatMessage(e.target.value)}
                onKeyPress={(e) => e.key === 'Enter' && handleChat()}
                placeholder="Ask this car anything..."
                className={`flex-1 px-4 py-3 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 transition-all duration-200 ${
                  darkMode 
                    ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                    : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
                }`}
              />
              <button
                onClick={handleChat}
                className="px-6 py-3 bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 rounded-xl font-semibold text-white transition-all duration-200 shadow-lg"
              >
                Send
              </button>
            </div>
          </div>
        </section>

        {/* Video Generator */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-pink-900/20 border border-pink-700' 
            : 'bg-gradient-to-br from-white to-pink-50 border border-pink-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-pink-600 to-rose-600 bg-clip-text text-transparent">Video Generator</h2>
          <div className="flex flex-col md:flex-row gap-4 justify-center items-center">
            <input
              placeholder="Lamborghini Aventador drifting Tokyo"
              className={`px-6 py-4 rounded-xl w-full md:w-96 focus:outline-none focus:ring-2 focus:ring-pink-500 focus:border-pink-500 transition-all duration-200 ${
                darkMode 
                  ? 'bg-gray-700 border border-gray-600 text-gray-100 placeholder-gray-400' 
                  : 'bg-gray-50 border border-gray-200 text-gray-900 placeholder-gray-500'
              }`}
            />
            <button className="px-8 py-4 bg-gradient-to-r from-pink-600 to-rose-600 hover:from-pink-700 hover:to-rose-700 rounded-xl font-semibold text-lg text-white transition-all duration-200 transform hover:scale-105 shadow-lg">
              Generate Video
            </button>
          </div>
          <div className="mt-6 text-center text-gray-500">
            <p>AI-generated car videos coming soon...</p>
          </div>
        </section>

        {/* Saved Content */}
        <section className={`rounded-2xl shadow-lg p-8 transition-colors duration-300 ${
          darkMode 
            ? 'bg-gradient-to-br from-gray-800 to-amber-900/20 border border-amber-700' 
            : 'bg-gradient-to-br from-white to-amber-50 border border-amber-100'
        }`}>
          <h2 className="text-2xl font-bold mb-6 text-center bg-gradient-to-r from-amber-600 to-orange-600 bg-clip-text text-transparent">Saved Content</h2>
          <div className="text-center text-gray-500">
            <p>Your generated wallpapers and videos will appear here...</p>
          </div>
        </section>

      </div>

      {/* Trim Selection Popup */}
      {showTrimSelector && (
        <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50">
          <div className={`${darkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} rounded-2xl p-8 max-w-4xl w-full mx-4 max-h-[80vh] overflow-y-auto border shadow-2xl transition-colors duration-300`}>
            <div className="flex justify-between items-center mb-6">
              <h2 className={`text-2xl font-bold ${darkMode ? 'text-gray-100' : 'text-gray-900'}`}>
                Select Trim for {selectedCar}
              </h2>
              <button
                onClick={() => setShowTrimSelector(false)}
                className={`${darkMode ? 'text-gray-400 hover:text-gray-200' : 'text-gray-400 hover:text-gray-600'} text-2xl`}
              >
                ×
              </button>
            </div>
            
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {availableTrims.map((trim, index) => (
                <div
                  key={index}
                  onClick={() => handleTrimSelection(trim)}
                  className={`${darkMode ? 'bg-gray-700 border-gray-600 hover:border-blue-400' : 'bg-gray-50 border-gray-200 hover:border-blue-500'} rounded-xl p-6 border cursor-pointer transition-all duration-200 hover:scale-105`}
                >
                  <h3 className={`text-lg font-bold mb-3 ${darkMode ? 'text-gray-100' : 'text-gray-900'}`}>
                    {trim.trim_name || `${trim.year} ${trim.model}`}
                  </h3>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className={darkMode ? 'text-gray-400' : 'text-gray-600'}>HP:</span>
                      <span className={`font-mono ${darkMode ? 'text-gray-200' : 'text-gray-900'}`}>{trim.engine_power_ps}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className={darkMode ? 'text-gray-400' : 'text-gray-600'}>0-100:</span>
                      <span className={`font-mono ${darkMode ? 'text-gray-200' : 'text-gray-900'}`}>{trim.zero_to_100_kph}s</span>
                    </div>
                    <div className="flex justify-between">
                      <span className={darkMode ? 'text-gray-400' : 'text-gray-600'}>Top Speed:</span>
                      <span className={`font-mono ${darkMode ? 'text-gray-200' : 'text-gray-900'}`}>{trim.top_speed_kph} km/h</span>
                    </div>
                    <div className="flex justify-between">
                      <span className={darkMode ? 'text-gray-400' : 'text-gray-600'}>Year:</span>
                      <span className={`font-mono ${darkMode ? 'text-gray-200' : 'text-gray-900'}`}>{trim.year}</span>
                    </div>
                  </div>
                  <div className={`mt-4 pt-3 border-t ${darkMode ? 'border-gray-600' : 'border-gray-200'}`}>
                    <button className="w-full bg-blue-600 hover:bg-blue-700 text-white font-semibold py-2 px-4 rounded-lg transition-all duration-200">
                      Select This Trim
                    </button>
                  </div>
                </div>
              ))}
            </div>
            
            <div className="mt-6 text-center">
              <button
                onClick={() => setShowTrimSelector(false)}
                className="bg-gray-600 hover:bg-gray-700 text-white font-semibold py-3 px-6 rounded-lg transition-all duration-200"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Footer */}
      <footer className={`${darkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} border-t mt-16 transition-colors duration-300`}>
        <div className="container mx-auto px-6 py-8 text-center text-gray-500">
          <p>© 2024 CarVerse AI - Powered by AI Magic</p>
        </div>
      </footer>
    </div>
  );
}

export default App;
