<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Inertia\Inertia;

class SettingController extends Controller
{
    public function index()
    {
        $settings = $this->pk->settings;
        $account = $this->pk->currentAccount();

        return Inertia::render('Setting', [
            'settings' => $settings,
            'account' => $account,
        ]);
    }

    public function update(Request $request)
    {
        $settings = $this->pk->settings;
        $account = $this->pk->currentAccount();

        $settings->offset_t1 = $request->T1offset;
        $settings->offset_t2 = $request->T2offset;
        $settings->update();

        $account->bath_temperature = $request->Tboiler;
        $account->update();

        return redirect()->back()->with('success', 'Les paramètres ont été mis à jours.');
    }

    /**
     * Enregistre un calibrage fait à distance. Réservé à la station elle-même
     * (core/pk_agent.py), qui l'a d'abord fait confirmer par l'Ardbox.
     */
    public function calibrate(Request $request)
    {
        // Réponse directe : abort(403) afficherait la page « NoAccount » en 200
        if (! in_array($request->server('REMOTE_ADDR'), ['127.0.0.1', '::1'], true)) {
            return response()->noContent(403);
        }

        $data = $request->validate([
            'T1offset' => ['required', 'numeric', 'between:-20,20'],
            'T2offset' => ['required', 'numeric', 'between:-20,20'],
            'Tboiler' => ['required', 'numeric', 'between:10,90'],
        ]);

        $settings = $this->pk->settings;
        $settings->offset_t1 = $data['T1offset'];
        $settings->offset_t2 = $data['T2offset'];
        $settings->update();

        $account = $this->pk->currentAccount();
        $account->bath_temperature = $data['Tboiler'];
        $account->update();

        return response()->noContent();
    }
}
