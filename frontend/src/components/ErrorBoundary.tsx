import React from 'react'

type State = { hasError: boolean; error: Error | null }

export default class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  State
> {
  state: State = { hasError: false, error: null }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="h-screen w-screen flex items-center justify-center bg-navy-900 bg-topo-pattern">
          <div className="glass-panel rounded-2xl shadow-panel p-8 max-w-md text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-danger-500/15 flex items-center justify-center border border-danger-500/20">
              <svg className="w-8 h-8 text-danger-400" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
            </div>
            <h2 className="text-base font-display font-bold text-white/80 mb-2">Something went wrong</h2>
            <p className="text-xs text-white/40 mb-5 font-body">
              {this.state.error?.message || 'An unexpected error occurred.'}
            </p>
            <button
              onClick={() => {
                this.setState({ hasError: false, error: null })
                window.location.reload()
              }}
              className="bg-gradient-to-r from-amber-500 to-amber-600 text-navy-900 rounded-xl px-6 py-2.5 font-display font-semibold text-sm hover:from-amber-400 hover:to-amber-500 shadow-glow-amber transition-all"
            >
              Reload App
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
